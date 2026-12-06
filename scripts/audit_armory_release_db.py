#!/usr/bin/env python3
"""Compare every Armory release record with the Android database and its indexes."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from zipfile import ZipFile

from shared_content_tools import database_bytes, read_document, open_database


def read_database(path):
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        if db.execute('PRAGMA integrity_check').fetchall()[0][0] != 'ok':
            raise ValueError(f'SQLite integrity failure: {path}')
        fk_errors = [tuple(row) for row in db.execute('PRAGMA foreign_key_check')]
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        queries = {
            'items': 'SELECT * FROM items', 'tags': 'SELECT item_id,tag FROM tags',
            'item_search': 'SELECT id,name,tags,description FROM item_search',
            'item_cards': 'SELECT * FROM item_cards', 'item_prices': 'SELECT * FROM item_prices',
            'item_proficiencies': 'SELECT * FROM item_proficiencies',
        }
        return {name: [dict(r) for r in db.execute(sql)] for name, sql in queries.items()
                if name in tables}, fk_errors


def group(rows, key):
    result = {}
    for row in rows:
        result.setdefault(row[key], []).append(row)
    return result


def conversion_issues(item, panels, price, ids):
    profile = item.get('mechanics', {}).get('tabletop_profile') or {}
    panel = panels[0] if panels else {}
    issues = []
    fields = profile.get('fields')
    if not fields or fields != panel.get('fields') or not profile.get('rules_source') or (
            profile['rules_source'] != panel.get('rules_source')):
        issues.append('Conversion rules or modern source link differ from the card panel')
    counterpart = profile.get('counterpart_id')
    related = panel.get('related_item', {}).get('id')
    if counterpart != related or (counterpart and counterpart not in ids):
        issues.append('Missing or incorrect modern counterpart link')
    if not item['provenance'].get('locator') or not item['research_metadata'].get('source_page_verified'):
        issues.append('Missing verified original locator for reviewed conversion')
    base_values = item.get('valuation', {}).get('base_values', [])
    if not base_values or base_values[0].get('amount_gp') != price.get('base_cost_gp'):
        issues.append('Conversion appraisal differs from normalized value')
    if not price.get('basis') or not price.get('policy'):
        issues.append('Missing conversion appraisal rationale or policy')
    if item.get('record_kind') in ('structure', 'construction-component', 'integrated-weapon-system'):
        if price.get('policy') != 'construction-appraisal':
            issues.append('Installed construction uses the portable merchant policy')
        cost = item.get('structure', {}).get('construction', {}).get('cost_gp')
        if cost is not None and cost != price.get('base_cost_gp'):
            issues.append('Construction budget differs from the appraisal')
    return issues


def audit(archive, apk):
    with tempfile.TemporaryDirectory() as directory, ZipFile(archive) as bundle:
        release = json.loads(bundle.read('manifest.json'))
        apk_manifest = json.loads(read_document(apk, 'manifest.json'))
        if apk_manifest['content_version'] != release['content_version']:
            raise ValueError('APK and release versions differ')
        db_name = release['database']
        package_bytes = bundle.read(db_name)
        if hashlib.sha256(package_bytes).hexdigest() != release['files'][db_name]['sha256']:
            raise ValueError('Source manifest database digest mismatch')
        apk_bytes, shared_manifest = database_bytes(apk)
        shared = shared_manifest is not None
        if shared:
            if read_document(apk, 'source-catalog-manifest.json') != bundle.read('manifest.json'):
                raise ValueError('Packaged source catalog manifest differs from release')
            if apk_manifest.get('upstream_database_sha256') != release['files'][db_name]['sha256']:
                raise ValueError('Shared source database identity differs from release')
            if read_document(apk, 'sources.json') != bundle.read('catalog/sources.json'):
                raise ValueError('Shared source identity document differs from release')
        elif hashlib.sha256(apk_bytes).hexdigest() != apk_manifest['files'][db_name]['sha256']:
            raise ValueError('Manifest database digest mismatch')
        root = Path(directory)
        (root / 'release.db').write_bytes(package_bytes)
        (root / 'apk.db').write_bytes(apk_bytes)
        catalog, catalog_fk = read_database(root / 'release.db')
        android, android_fk = read_database(root / 'apk.db')
        sources = {r['id']: r['record_count'] for r in json.loads(bundle.read('catalog/sources.json'))}
        prices = json.loads(bundle.read('catalog/supplements/item-prices.json'))['records']
        supplements = {}
        for name in bundle.namelist():
            if name.startswith('catalog/supplements/') and name.endswith('.json'):
                filename = Path(name).name
                content = bundle.read(name)
                if (shared or filename != 'item-prices.json') and read_document(apk, 'web/' + filename) != content:
                    raise ValueError(f'APK supplement differs: {filename}')
                supplements[filename] = json.loads(content)
        values, variants, families = {}, {}, {}
        derived_issues = []
        if shared:
            with sqlite3.connect(root / 'apk.db') as db:
                db.row_factory = sqlite3.Row
                values = {r['item_id']: dict(r) for r in db.execute('SELECT * FROM content_item_values')}
                variants = group([dict(r) for r in db.execute('SELECT * FROM item_variants')], 'parent_item_id')
                effective_tags = group([dict(r) for r in db.execute('SELECT item_id,tag FROM effective_tags')], 'item_id')
                mappings = {r['catalog_item_id']: dict(r) for r in db.execute('SELECT * FROM content_crafting_items WHERE catalog_item_id IS NOT NULL')}
            overlay = json.loads(read_document(apk, 'web/item-variants.json'))
            families = overlay.get('families', {})
            typed = {id for id, value in values.items() if value['quote_status'] == 'requires_variant'}
            if typed != set(families) or set(variants) != set(families):
                derived_issues.append('Typed variant-family identities differ from authored overlay')
            declared = set(shared_manifest.get('derived_index_overrides', {}).get('unpriced_family_ids', []))
            if declared != set(families):
                derived_issues.append('Declared unpriced-family overrides differ from authored overlay')
            for id, family in families.items():
                typed_rows = {row['id']: row for row in variants.get(id, [])}
                expected = {row['id']: row for row in family['variants']}
                if set(typed_rows) != set(expected):
                    derived_issues.append(id + ': variant identities differ from authored overlay')
                    continue
                for variant_id, definition in expected.items():
                    row = typed_rows[variant_id]
                    if (row['parent_item_id'] != id or row['name'] != definition['name'] or
                        row['ruleset'] != family['ruleset'] or row['ruleset'] != definition['ruleset'] or
                        row['rarity'] != definition['rarity'] or row['value_cp'] != definition['guide_value_cp'] or
                        json.loads(row['profile_json']) != definition['profile'] or
                        json.loads(row['source_refs_json']) != definition.get('source_refs', family.get('source_refs')) or
                        row['valuation_basis'] != definition.get('valuation_basis', family['valuation_basis'])):
                        derived_issues.append(variant_id + ': typed variant differs from authored source-backed definition')
                value = values[id]
                if (value['magic_status'] != 'magical' or value['rarity_mode'] != 'varies' or
                    value['effective_value_cp'] is not None or
                    value['min_value_cp'] != family['guide_value_min_cp'] or value['max_value_cp'] != family['guide_value_max_cp'] or
                    'magic' not in {row['tag'] for row in effective_tags.get(id, [])} or
                    'mundane' in {row['tag'] for row in effective_tags.get(id, [])}):
                    derived_issues.append(id + ': family classification/value range is not the authored typed contract')
            source_taxonomy = json.loads(bundle.read('catalog/taxonomy/entities.json'))
            if read_document(apk, 'source-taxonomy.json') != bundle.read('catalog/taxonomy/entities.json'):
                derived_issues.append('Preserved source taxonomy differs from release')
            effective = {r['id']: r for r in json.loads(read_document(apk, 'entities.json'))['entities']}
            expected_taxonomy = {r['id']: r for r in source_taxonomy['entities']}
            canonical_path = Path(__file__).resolve().parents[1] / 'catalog/taxonomy/entities.json'
            canonical_bytes = canonical_path.read_bytes()
            canonical = {r['id']: r for r in json.loads(canonical_bytes)['entities']}
            if hashlib.sha256(canonical_bytes).hexdigest() != shared_manifest['inputs']['canonical_taxonomy_sha256']:
                derived_issues.append('Canonical taxonomy input fingerprint differs from authored registry')
            while True:
                missing = {p for r in expected_taxonomy.values() for p in r.get('parent_ids', []) if p not in expected_taxonomy}
                additions = {id: canonical[id] for id in missing if id in canonical}
                if not additions:
                    break
                expected_taxonomy.update(additions)
            if effective != expected_taxonomy:
                derived_issues.append('Effective taxonomy is not exactly source plus documented canonical parent closure')
            if set(values) != {row['id'] for row in catalog['items']}:
                derived_issues.append('Effective value projection has missing or extra item IDs')

    rows = {row['id']: row for row in catalog['items']}
    ids = set(rows)
    indexed = {
        name: group(data, 'item_id' if name in ('tags', 'item_prices', 'item_proficiencies') else 'id')
        for name, data in android.items()
    }
    original_search = group(catalog['item_search'], 'id')
    global_issues = list(derived_issues)
    if catalog_fk or android_fk:
        global_issues.append({'foreign_key_errors': [catalog_fk, android_fk]})
    if dict(Counter(row['source_id'] for row in rows.values())) != sources:
        global_issues.append('Source counts do not match the manifest')
    for name in ('items', 'item_search', 'item_cards', 'item_prices'):
        if set(indexed[name]) != ids:
            global_issues.append(f'{name} has missing or extra stable IDs')
    for name in ('tags', 'item_proficiencies'):
        if set(indexed[name]) - ids:
            global_issues.append(f'{name} has orphan item IDs')
    for name, supplement in supplements.items():
        for section in ('records', 'modern', 'public'):
            if set(supplement.get(section, {})) - ids:
                global_issues.append(f'{name}:{section} has orphan supplement keys')
    checks = []
    for item_id, row in rows.items():
        item = json.loads(row['data_json'])
        issues = []
        for field in ('id', 'name', 'name_key', 'source_id', 'ruleset', 'type', 'rarity'):
            if item.get(field) != row[field]:
                issues.append(f'SQL/JSON mismatch: {field}')
        if item['image']['path'] != row['image_path']:
            issues.append('SQL/JSON image mismatch')
        base = item.get('base_item_id')
        if base and base not in ids:
            issues.append(f'Missing base item: {base}')
        if {r['tag'] for r in indexed['tags'].get(item_id, [])} != set(item['tags']):
            issues.append('APK tags differ from payload')
        for index in ('items', 'item_search', 'item_cards', 'item_prices'):
            if len(indexed[index].get(item_id, [])) != 1:
                issues.append(f'Expected one {index} row')
        if not issues:
            if indexed['items'][item_id][0] != row:
                issues.append('APK item differs from release')
            if indexed['item_search'][item_id] != original_search.get(item_id):
                issues.append('APK search row differs from release')
            card = indexed['item_cards'][item_id][0]
            allowed_family = shared and item_id in families
            source_varies = isinstance(row.get('rarity'), str) and row['rarity'].strip().casefold() == 'varies'
            allowed_varies = shared and (allowed_family or source_varies)
            for key in row:
                if key == 'data_json':
                    continue
                if allowed_varies and key == 'rarity':
                    if card[key] != 'Varies':
                        issues.append('Variant family grid rarity must be exactly Varies')
                    continue
                if card[key] != row[key]:
                    issues.append('Android card projection differs from release: ' + key)
            if shared:
                value = values.get(item_id)
                if allowed_varies and (not value or value.get('rarity_mode') != 'varies' or card.get('rarity_key') != 'varies'):
                    issues.append('Source/family variable rarity mode and filter index must remain varies')
                if not value:
                    issues.append('Missing effective shared valuation')
                elif allowed_family:
                    if card.get('rarity_key') != 'varies':
                        issues.append('Variant family rarity filter index must be exactly varies')
                    if card.get('price_copper') is not None or card.get('buy_copper') is not None:
                        issues.append('Variant family still exposes a scalar price/budget index')
                    if item_id == 'open5e-srd-2024:srd-2024_potion-of-giant-strength' and len(variants.get(item_id, [])) != 6:
                        issues.append('Giant Strength requires all six authored variants')
                else:
                    mapping = mappings.get(item_id)
                    expected_cp = (mapping['source_value_cp'] if mapping['source_value_cp'] is not None else mapping['appraisal_value_cp']) if mapping else int(Decimal(prices[item_id]['base_cost_gp']) * 100)
                    if value['quote_status'] != 'reference_value' or value['effective_value_cp'] != expected_cp:
                        issues.append('Effective shared guide value differs from canonical source-first policy')
                    if card.get('price_copper') != value['effective_value_cp'] or card.get('buy_copper') != value['effective_value_cp']:
                        issues.append('Price/budget index differs from universal effective guide value')
            price = prices.get(item_id)
            apk_price = json.loads(indexed['item_prices'][item_id][0]['price_json'])
            if not price or any(apk_price.get(k) != v for k, v in price.items()):
                issues.append('Android price differs from release')
            elif any(Decimal(price[key]) <= 0 for key in ('base_cost_gp', 'base_buy_gp', 'base_sell_gp')):
                issues.append('Missing positive price')
        if row['source_id'] == 'bg3-wiki':
            details = supplements.get('curated-item-details.json', {}).get('records', {}).get(item_id, [])
            metadata = item.get('research_metadata', {})
            source_refs = metadata.get('source_refs', [])
            payload = {key: value for key, value in item.items() if key != 'research_metadata'}
            record_hash = hashlib.sha256(json.dumps(
                payload, sort_keys=True, ensure_ascii=False, separators=(',', ':')
            ).encode('utf-8')).hexdigest()
            if metadata.get('record_content_sha256') != record_hash:
                issues.append('BG3 record digest mismatch')
            if len(details) != 1 or not source_refs or details[0]['source'] != source_refs[0]['url']:
                issues.append('BG3 rules panel or pinned primary source mismatch')
            if item['rarity'] and '*' in item['rarity']:
                issues.append('Source annotation in rarity')
        result = {'id': item_id, 'name': row['name'], 'issues': issues}
        if row['source_id'] == 'bg3-wiki':
            result['pinned_links'] = [ref['url'] for ref in source_refs]
        if row['source_id'] == 'gaz1-karameikos-local' or item['mechanics'].get('tabletop_profile'):
            price = prices.get(item_id, {})
            panels = supplements.get('curated-item-details.json', {}).get('records', {}).get(item_id, [])
            issues.extend(conversion_issues(item, panels, price, ids))
            if all(key in price for key in ('base_cost_gp', 'base_buy_gp', 'base_sell_gp')):
                result['conversion_prices'] = {key: price[key] for key in ('base_cost_gp', 'base_buy_gp', 'base_sell_gp')}
        checks.append(result)
    report = {'release': release['content_version'], 'sources': sources,
              'global_issues': global_issues, 'records': checks}
    if shared:
        report['shared_content'] = {'database_sha256': shared_manifest['database_sha256'],
                                    'content_version': shared_manifest['content_version'],
                                    'document_count': len(shared_manifest['documents']),
                                    'family_ids': sorted(families),
                                    'canonical_taxonomy_closure_verified': not any('taxonomy' in str(issue) for issue in derived_issues)}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('apk', type=Path)
    args = parser.parse_args()
    report = audit(args.archive, args.apk)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return bool(report['global_issues'] or any(r['issues'] for r in report['records']))


if __name__ == '__main__':
    raise SystemExit(main())
