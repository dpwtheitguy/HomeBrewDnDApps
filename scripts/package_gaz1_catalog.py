#!/usr/bin/env python3
"""Layer reviewed adventure and Gazetteer equipment onto a verified Armory release."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import sqlite3
import tempfile
from decimal import Decimal
from pathlib import Path
import sys
from zipfile import ZipFile

from package_catalog import ROOT, package, verify_archive
from package_srd_catalog import write
from record_context import attach_context
from research_packs import build_research_packs

sys.path.insert(0, str(ROOT / 'shared'))
from economy import bg3_style_quote
from catalog_taxonomy import Taxonomy, associate
from item_enrichment import enrich
from item_pricing import RARITY, construction, money

@dataclass(frozen=True)
class Gazetteer:
    code: str
    region: str
    label: str
    scan_sha256: str | None
    source_id: str
    setting: str = 'mystara'
    legacy_ruleset: str = 'dnd-becmi'
    resource_key: str | None = None
    folder: str = 'mystara'

    @property
    def resource_id(self):
        return self.resource_key or f'mystara-{self.code.lower()}'

    @property
    def index_path(self):
        return Path('settings', self.folder, f'{self.code.lower()}-source-index.json')

    @property
    def fixture_path(self):
        return self.index_path.with_name(f'{self.code.lower()}-2024.json')


GAZ1 = Gazetteer('GAZ1', 'karameikos', 'Karameikos',
                 '3f90c788cfe58b4cc0d411e7ed34d0b06984bfb700abdc73afba17250c6ec92c', 'gaz1-karameikos-local')
GAZ2 = Gazetteer('GAZ2', 'ylaruam', 'Ylaruam',
                 'dc6eb03eddfe46235253afa59983203a26e2076d9c71913da67cf2fdddde5436', 'gaz2-ylaruam-local')
GAZ3 = Gazetteer('GAZ3', 'glantri', 'Glantri',
                 'bdab6a749432ba56fbcf736c44cb697fb69c51f63035a0f638dd0147c68bdd60', 'gaz3-glantri-local')
GAZ4 = Gazetteer('GAZ4', 'ierendi', 'Ierendi',
                 '7eeb3a9aa1508597902f38a438f5eb5820617a2e68e8753e1f2084c725f0e9d6', 'gaz4-ierendi-local')
GAZ5 = Gazetteer('GAZ5', 'alfheim', 'Alfheim',
                 'e6e0a71714aba5b4957d5146c540e96116919c38ffad81d55dcaa669f1cfb9a6', 'gaz5-alfheim-research')
GAZ6 = Gazetteer('GAZ6', 'rockhome', 'Rockhome',
                 'f57437cad43473216875ef571778f3949664288f8f7a2e3fb83827ad3a162853', 'gaz6-rockhome-research')
GAZ7 = Gazetteer('GAZ7', 'northern-reaches', 'Northern Reaches',
                 'a302100a692c308334d1756ea54af1cdf220546fd28ca2378c010957795115a3', 'gaz7-northern-reaches')
GAZ8 = Gazetteer('GAZ8', 'five-shires', 'Five Shires',
                 '000ea0e3dcd66be61d8a4f6ccd601663b5c55a2f32c491a08f91b78bacad22dc', 'gaz8-five-shires')
GAZ9 = Gazetteer('GAZ9', 'minrothad', 'Minrothad',
                 '89e086f7531f4cdd6a8eae443fc8b01f8a438d4d45f9cdb9de0de221513fec2b', 'gaz9-minrothad')
GAZ10 = Gazetteer('GAZ10', 'broken-lands', 'Broken Lands',
                  'd4ada6d243435aa3fb7377106c309fd1d13dcbc2ca72b94783e46b6125982066', 'gaz10-broken-lands')
GAZ11 = Gazetteer('GAZ11', 'darokin', 'Darokin',
                  'cd0a1e05c5fbd46fc7eb2336f3d64c0033e70a84ded7272b3722a3035dbcb9f3', 'gaz11-darokin')
GAZ12 = Gazetteer('GAZ12', 'ethengar', 'Ethengar',
                  '3af60d38cab363cc9746af761f686c2b217d53e1ba4bd2a1d6b221560024efc6', 'gaz12-ethengar')
GAZ13 = Gazetteer('GAZ13', 'shadow-elves', 'Shadow Elves',
                  'f52baf7664afa611df72d28d7eb7fd60607e63ca958c738ddcc8dc150213f4a3', 'gaz13-shadow-elves')
GAZ14 = Gazetteer('GAZ14', 'atruaghin', 'Atruaghin',
                  '3f43a24b29cf1b4e0139184e332575252aa233c29fddf3faad871b70fb80f897', 'gaz14-atruaghin')
BOOKS = {book.code.lower(): book for book in (
    GAZ1, GAZ2, GAZ3, GAZ4, GAZ5, GAZ6, GAZ7, GAZ8, GAZ9, GAZ10, GAZ11, GAZ12, GAZ13, GAZ14,
)}
TOA = Gazetteer('tomb-annihilation', 'chult', 'Tomb of Annihilation', None, 'tomb-annihilation',
                'forgotten-realms', 'dnd-2014', 'tomb-annihilation', 'backlog')
AMBER = Gazetteer('mark-of-amber', 'glantri', 'Mark of Amber', None, 'mark-of-amber-reference',
                  legacy_ruleset='adnd-2e', resource_key='mark-of-amber')
SOURCE_BOOKS = {**BOOKS, TOA.code: TOA, AMBER.code: AMBER}
SOURCE = GAZ1.source_id
FIXTURE = ROOT / 'catalog/settings/mystara/gaz1-2024.json'


def source_records(source, target, book=GAZ1):
    path = source / book.index_path
    icons = json.loads((target / 'images/manifest.json').read_text())['icons']
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        staged = root / 'catalog/raw/setting-reference-indexes' / path.name
        staged.parent.mkdir(parents=True)
        staged.symlink_to(path.resolve())
        records, (origin,) = build_research_packs([], icons, root)
    for item in records:
        associations = {}
        for row in item['associations']:
            associations[(row['entity_id'], row['role'])] = row
        item['associations'] = list(associations.values())
    return {item['id']: attach_context(item, origin, ROOT) for item in records}, origin


def remove_previous_book(db, book):
    for table, column in (('associations', 'item_id'), ('resource_items', 'item_id'),
                          ('tags', 'item_id'), ('item_search', 'id')):
        db.execute(f'DELETE FROM {table} WHERE {column} IN (SELECT id FROM items WHERE source_id=?)',
                   (book.source_id,))
    return {item_id for (item_id,) in db.execute('DELETE FROM items WHERE source_id=? RETURNING id',
                                                (book.source_id,))}


def add_records(source, target, fixture, book=GAZ1):
    prices_path = target / 'supplements/item-prices.json'
    details_path = target / 'supplements/curated-item-details.json'
    prices = json.loads(prices_path.read_text())
    details = json.loads(details_path.read_text())
    source_items, origin = source_records(source, target, book)
    icons = json.loads((target / 'images/manifest.json').read_text())['icons']
    source_label = book.label if book.scan_sha256 is None else book.code
    source_taxonomy = Taxonomy(source / 'taxonomy/entities.json')
    resource = next(row for row in json.loads((source / 'resources/requested-resources.json').read_text())['resources']
                    if row['id'] == book.resource_id)
    resource = {**resource, 'direct_or_inspired_records': len(fixture['records']), 'context_only_records': 0,
                'coverage_status': ('original-scope-audited' if resource['original_item_audit_status'] == 'complete'
                                    else 'selected-drafts-and-or-references')}
    dispositions = {item_id: item['mechanics']['reference_metadata']['armory_disposition']
                    for item_id, item in source_items.items()}
    approved = {'2024-counterpart', '2024-campaign-conversion'}
    if {item_id for item_id, status in dispositions.items() if status in approved} != fixture['records'].keys():
        raise ValueError(f'{book.code} disposition and packaged item IDs differ')
    if resource['original_item_audit_status'] == 'complete' and 'review-queued' in dispositions.values():
        raise ValueError(f'{book.code} cannot be marked complete with queued records')
    with sqlite3.connect(target / 'indexes/items.sqlite3') as db:
        db.execute('PRAGMA foreign_keys=ON')
        for item_id in remove_previous_book(db, book):
            prices['records'].pop(item_id, None)
            details['records'].pop(item_id, None)
        db.execute('INSERT OR REPLACE INTO resources VALUES (?,?,?,?,?)', (
            resource['id'], resource['label'], resource['kind'], resource['coverage_status'], json.dumps(resource)))
        for item_id, draft in fixture['records'].items():
            item = source_items.get(item_id)
            if not item or item['name'] != draft['name']:
                raise ValueError(f'{book.code} identity mismatch for {item_id}')
            locator = item['provenance']['locator']
            evidence_url = item['provenance']['source_url']
            preview = 'preview_pdf_page' in locator
            page_number = locator.get('preview_pdf_page' if preview else 'pdf_page')
            if book.scan_sha256 is None:
                page_valid = (item['provenance'].get('original_publication_verified') and
                              evidence_url == draft.get('source_page'))
                if 'page' not in draft:
                    page_valid = page_valid and bool(locator.get('section')) and locator['section'] == draft.get('section')
            else:
                page_valid = (item['provenance'].get('source_file_sha256') == book.scan_sha256 and
                              (not preview or item['provenance'].get('original_publication_verified')) and
                              page_number == draft.get('pdf_page', (draft.get('page') or 0) + 1))
            if not page_valid or locator.get('printed_page') != draft.get('page'):
                raise ValueError(f'{book.code} source locator mismatch for {item_id}')
            tags = {tag for tag in item['tags'] if tag != 'reference:source' and not tag.startswith('ruleset:')}
            rarity = draft.get('rarity', 'rare')
            source_type = item['type']
            item_type = draft.get('type', source_type)
            magic = rarity is not None
            published = 'counterpart' in draft
            if published != (dispositions[item_id] == '2024-counterpart'):
                raise ValueError(f'{book.code} counterpart disposition mismatch for {item_id}')
            if published:
                counterpart = db.execute('SELECT name, ruleset, rarity FROM items WHERE id=?',
                                         (draft['counterpart'],)).fetchone()
                if not counterpart or counterpart[1:] != ('dnd-2024', rarity):
                    raise ValueError(f'Invalid 2024 counterpart edition or rarity for {item_id}')
            content_status = 'source-based-2024' if published else 'original-draft'
            tabletop_status = 'adapted-2024'
            tags.update(('ruleset:dnd-2024', f'tabletop:{tabletop_status}', f'region:{book.region}',
                         f'publication:{book.resource_id}', 'magic' if magic else 'mundane', f'type:{item_type}'))
            if magic:
                tags.add(f'rarity:{rarity}')
            if 'base_item_id' in draft:
                item['base_item_id'] = draft['base_item_id']
                tags.update(tag for (tag,) in db.execute('SELECT tag FROM tags WHERE item_id=?', (item['base_item_id'],))
                            if tag.startswith(('damage:', 'property:', 'category:')))
            tags.update(draft.get('tags', []))
            item.update(ruleset='dnd-2024', rarity=rarity, magic=magic, type=item_type, category=item_type, tags=sorted(tags),
                        description=draft['summary'], content_status=content_status, tabletop_status=tabletop_status)
            if 'icon' in draft:
                item['image'] = {**icons[draft['icon']], 'specific_art': None}
            item['mechanics'].update(draft.get('mechanics', {}))
            for field in ('record_kind', 'structure'):
                if field in draft:
                    item[field] = draft[field]
            item['requires_attunement'] = draft.get('requires_attunement', source_type == 'wand')
            if item['requires_attunement']:
                item['tags'] = sorted(set(item['tags']) | {'attunement:required'})
            if source_type == 'wand' and item['requires_attunement']:
                item['mechanics'].setdefault('source_fields', {})['attunement_detail'] = 'By a spellcaster'
            cultures = draft.get('culture_ids', [])
            context = [(f'region:{book.region}', 'regional-context'), (f'setting:{book.setting}', 'setting')]
            context.extend((f'culture:{culture}', 'cultural-association') for culture in cultures)
            for entity_id, role in context:
                association = next((entry for entry in item['associations'] if entry['entity_id'] == entity_id), None)
                if association is None:
                    association = {'entity_id': entity_id, 'role': role, 'status': 'source-index-reference',
                                   'evidence': {'url': fixture['source'], 'locator': locator}}
                    item['associations'].append(association)
            item['presentation'].update(tldr=draft['summary'], details=None,
                                        creative_use={'text': draft['fields']['Creative use'], 'requires_dm_ruling': True})
            item['mechanics']['tabletop_profile'] = {
                'ruleset': 'dnd-2024',
                'rules_source': draft['rules_source'],
                'fields': draft['fields'],
            }
            if published:
                item['mechanics']['tabletop_profile']['counterpart_id'] = draft['counterpart']
            if 'base_item_id' in draft:
                item['provenance']['base_rules_id'] = draft['base_item_id']
            item['resource_ids'] = [resource['id']]
            metadata = item['research_metadata']
            metadata['resource_ids'] = item['resource_ids']
            evidence_kind = ('original book page' if book.scan_sha256 is None else
                             'publisher preview' if preview else 'original scan')
            if book.scan_sha256 is None and 'page' not in draft:
                evidence_kind = 'original room description'
            metadata.update(reported_ruleset=book.legacy_ruleset, original_publication_verified=True,
                            source_page_verified=True, verification_status=content_status,
                            verification_scope=f'The item identity and listed legacy facts were checked against the {source_label} {evidence_kind}.')
            metadata['source_refs'].append({
                'url': evidence_url, 'kind': 'research-evidence', 'label': f'{source_label} {evidence_kind}',
                'locator': locator,
                **({'file_sha256': book.scan_sha256} if book.scan_sha256 else {}),
            })
            for url, label in ((draft.get('legacy_rules_source', fixture.get('legacy_rules')), 'Legacy rules comparator'),
                               (draft['rules_source'], '2024 rules comparator'),
                               (draft.get('price_rules_source'), 'Pricing and crafting comparator'),
                               (draft.get('pandius'), 'Pandius variant research')):
                if url:
                    metadata['source_refs'].append({'url': url, 'kind': 'research-evidence', 'label': label})
            metadata['change_log'] = [change for change in metadata['change_log']
                                      if change['kind'] not in {'metadata-projection', 'unknown-value'}]
            metadata['change_log'].append({'id': f'{book.code.lower()}-2024', 'kind': 'conversion',
                                           'description': draft['changes'], 'changes_gameplay': True})
            if 'value_gp' in draft:
                value = Decimal(str(draft['value_gp']))
            elif published:
                value = Decimal(prices['records'][draft['counterpart']]['base_cost_gp'])
            else:
                value = Decimal(RARITY[rarity]) * Decimal(draft.get('rarity_value_factor', '1')) + draft.get('chassis_gp', 0)
            if construction(item):
                buy, sell, policy = value * Decimal('1.25'), value / 2, 'construction-appraisal'
            else:
                quote = bg3_style_quote(value)
                buy, sell, policy = Decimal(quote['buy_estimate_gp']), Decimal(quote['sell_estimate_gp']), quote['policy_id']
            item = associate(enrich(item), source_taxonomy)
            if item.get('base_item_id'):
                parent = db.execute('SELECT data_json FROM items WHERE id=?', (item['base_item_id'],)).fetchone()
                if not parent:
                    raise ValueError(f'Missing 2024 base equipment for {item_id}')
                base_access = json.loads(parent[0])['access']
                item['access']['proficiency_interactions'] = base_access['proficiency_interactions']
                item['access']['status'] = base_access['status']
            item['valuation'].update(
                base_values=[{'amount_gp': money(value), 'economy_id': 'dnd-2024-appraisal',
                              'context': f'{book.code.lower()}-2024-appraisal',
                              'status': draft.get('base_value_status', 'author-estimate')}],
                preferred_policy_id=policy, missing_value_reason=None,
                reference_quote=None if construction(item) else quote,
                reference_quote_assumptions=None if construction(item)
                else item['valuation']['reference_quote_assumptions'])
            metadata['change_log'].append({'id': f'{book.code.lower()}-2024-appraisal', 'kind': 'price-estimate',
                                           'description': draft['price_basis'], 'changes_gameplay': False})
            metadata['record_content_sha256'] = hashlib.sha256(json.dumps(
                {key: value for key, value in item.items() if key != 'research_metadata'},
                sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
            db.execute('INSERT INTO items VALUES (?,?,?,?,?,?,?,?,?)',
                       (item_id, item['name'], item['name_key'], book.source_id, item['ruleset'], item_type,
                        rarity, item['image']['path'], json.dumps(item, ensure_ascii=False)))
            db.executemany('INSERT INTO tags VALUES (?,?)', ((item_id, tag) for tag in item['tags']))
            db.executemany('INSERT INTO associations VALUES (?,?,?,?)', (
                (item_id, entry['entity_id'], entry['role'], json.dumps(entry)) for entry in item['associations']))
            searchable = ' '.join([item['description'], draft['legacy'], *draft['fields'].values()])
            db.execute('INSERT INTO item_search VALUES (?,?,?,?)',
                       (item_id, item['name'], ' '.join(item['tags']), searchable))
            db.execute('INSERT INTO resource_items VALUES (?,?,?,?)',
                       (item_id, resource['id'], 'source-pack', 'original-page-verified'))
            prices['records'][item_id] = {
                'base_cost_gp': money(value), 'base_buy_gp': money(buy), 'base_sell_gp': money(sell),
                'method': draft.get('price_method', 'magic-rarity' if magic else 'equipment-analogue'),
                'economy_id': 'dnd-2024-appraisal', 'basis': draft['price_basis'],
                'policy': policy, 'scope': draft.get('price_scope', 'One item'), 'appraisal_only': True,
            }
            play = dict(label=f'{book.label} · 2024 tabletop rules',
                        status='published-reference' if published else 'original-draft',
                        source=fixture['source'], rules_source=draft['rules_source'], fields=draft['fields'])
            if published:
                play['related_item'] = {'id': draft['counterpart'], 'label': f'Open 2024 {counterpart[0]}'}
            else:
                play['profile_kind'] = 'custom-2024-draft'
            if preview:
                source_page = f'Publisher preview · PDF p. {page_number}'
            elif 'page' in draft:
                source_page = f'Printed p. {draft["page"]}'
            elif book.scan_sha256 is None:
                source_page = locator['section']
            else:
                source_page = f'Foldout · PDF p. {page_number}'
            details['records'][item_id] = [
                play,
                dict(label=f'{source_label} · {source_page}', status='source-reported',
                     source=evidence_url, fields={'Legacy facts': draft['legacy'], 'Conversion notes': draft['changes']}),
            ]
        if db.execute('PRAGMA integrity_check').fetchone() != ('ok',) or db.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError(f'Invalid {book.code} catalog database')
        used_entities = {row[0] for row in db.execute('SELECT DISTINCT entity_id FROM associations')}
    write(prices_path, prices)
    write(details_path, details)
    path = target / 'taxonomy/entities.json'
    taxonomy = json.loads(path.read_text())
    known = {entity['id'] for entity in taxonomy['entities']}
    taxonomy['entities'].extend(entity for entity in json.loads((source / 'taxonomy/entities.json').read_text())['entities']
                                if entity['id'] in used_entities - known)
    if used_entities - {entity['id'] for entity in taxonomy['entities']}:
        raise ValueError(f'{book.code} association is missing a taxonomy entry')
    write(path, taxonomy)
    path = target / 'sources.json'
    sources = [entry for entry in json.loads(path.read_text()) if entry['id'] != book.source_id]
    sources.append({**origin, 'name': resource['label'] if book.scan_sha256 is None else f"{book.code} · {resource['label']}",
                    'ruleset': 'dnd-2024', 'record_count': len(fixture['records']),
                    'coverage': 'Source-verified equipment with 2024 rules for DM review.',
                    'distribution_status': 'Sourced metadata and original conversion rules.'})
    write(path, sources)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('--version', required=True)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--book', choices=SOURCE_BOOKS, action='append')
    selection.add_argument('--all-books', action='store_true', help='Layer the reviewed GAZ1–14 fixtures')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp, ZipFile(args.baseline) as archive:
        manifest = archive.read('manifest.json')
        files = json.loads(manifest)['files']
        verify_archive(args.baseline, manifest, files)
        archive.extractall(temp, files)
        target = Path(temp) / 'catalog'
        for code in BOOKS if args.all_books else dict.fromkeys(args.book or ['gaz1']):
            book = SOURCE_BOOKS[code]
            fixture = ROOT / 'catalog' / book.fixture_path
            add_records(ROOT / 'catalog', target, json.loads(fixture.read_text()), book)
        print(package(args.version, ROOT / 'outputs', target))


if __name__ == '__main__':
    main()
