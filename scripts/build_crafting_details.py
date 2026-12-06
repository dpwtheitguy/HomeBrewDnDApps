#!/usr/bin/env python3
"""Build offline, readable item cards from the exact packaged Armory catalog.

Copies item-specific mechanics and matching reviewed supplements. This is not a
new transcription or a claim to contain the entire rulebook. No live HTTP reads.
"""
import argparse
import importlib.util
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
_INLINE_SPEC = importlib.util.spec_from_file_location('crafting_inline_cards', Path(__file__).with_name('crafting_inline_cards.py'))
_INLINE_MODULE = importlib.util.module_from_spec(_INLINE_SPEC)
_INLINE_SPEC.loader.exec_module(_INLINE_MODULE)
validate_inline_card = _INLINE_MODULE.validate_inline_card
EQUIPMENT = 'https://www.dndbeyond.com/sources/dnd/br-2024/equipment'
ATTRIBUTION = ('This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.')
COATING_RULES_SOURCE = 'https://bg3.wiki/w/index.php?oldid=438130'
COATING_THROW_SOURCE = 'https://bg3.wiki/w/index.php?oldid=428492'
COATING_RULES = (
    'Apply one dose as a Bonus Action to the active melee or ranged weapon set. '
    'When dual wielding, both weapons in that set receive it; the other set requires another dose and Bonus Action. '
    'The coating lasts 10 turns. A weapon set can have only one coating, and dipping replaces or is replaced by a coating. '
    'Thrown weapons do not apply coating or dipping damage; check this item’s limits for other effects. Throwing the bottle is a separate use: '
    'apply only the item-specific throwing rules below, not its full 10-turn weapon effect.'
)
# Additional facts from pinned sources that are not yet in the frozen Armory
# supplement. Keep them separate rather than changing the canonical catalog.
ITEM_CLARIFICATIONS = json.loads((ROOT / 'shared/crafting/item-clarifications.json').read_text())


def readable(value):
    """Keep source wording, but turn source Markdown tables into readable rows."""
    if not isinstance(value, str):
        value = str(value)
    value = re.sub(r'!\[([^]]*)\]\([^)]*\)', r'\1', value)
    value = re.sub(r'\[([^]]+)\]\(([^)]+)\)', r'\1', value)
    value = re.sub(r'(?m)^#{1,6}\s+', '', value)
    value = value.replace('***', '').replace('**', '').replace('`', '')
    value = re.sub(r'(?<!\w)\*([^*\n]+)\*(?!\w)', r'\1', value)
    rows = []
    headers = None
    for line in value.splitlines():
        if line.strip().startswith('|') and line.strip().endswith('|'):
            cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
            if all(re.fullmatch(r'[:\- ]+', cell or '-') for cell in cells):
                continue
            if headers is None:
                headers = cells
                continue
            rows.append(' · '.join(f'{headers[i]}: {cell}' if i < len(headers) else cell for i, cell in enumerate(cells)))
        else:
            headers = None
            rows.append(line.rstrip())
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(rows)).strip()


def number_text(value):
    """Preserve source precision without showing insignificant trailing zeros."""
    try:
        return format(Decimal(str(value)).normalize(), 'f')
    except InvalidOperation:
        return str(value)


def build(catalog, pack, output):
    with ZipFile(catalog) as archive, tempfile.TemporaryDirectory() as td:
        manifest = json.loads(archive.read('manifest.json'))
        db_bytes = archive.read(manifest['database'])
        if hashlib.sha256(db_bytes).hexdigest() != manifest['files'][manifest['database']]['sha256']:
            raise ValueError('Catalog database checksum mismatch')
        db_path = Path(td) / 'items.sqlite3'; db_path.write_bytes(db_bytes)
        with sqlite3.connect(db_path) as db:
            records = {d['id']: d for (raw,) in db.execute('SELECT data_json FROM items') for d in [json.loads(raw)]}
        def supplement(name):
            path = 'catalog/supplements/' + name + '.json'
            raw = archive.read(path)
            expected = manifest['files'].get(path, {}).get('sha256')
            if expected and hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError('Supplement checksum mismatch: ' + name)
            return json.loads(raw)
        supplements = {name: supplement(name) for name in ('curated-item-details', 'published-2024-weapon-facts', 'published-2024-armor-facts', 'core-magic-weapon-families', 'srd-2024-source-blocks')}
        cards = {}
        for recipe_item in pack['items']:
            catalog_id = recipe_item['catalog_item_id']
            inline = validate_inline_card(recipe_item, records)
            if catalog_id is None:
                if inline is None:
                    continue
                local_id = recipe_item['id']
                if local_id in cards or local_id in records:
                    raise ValueError('Duplicate offline card identity: ' + local_id)
                provenance = inline['provenance']
                sections = [{'title': row['title'], 'text': readable(row['text'])} for row in inline['sections']]
                kinds = {'tabletop-reskin': 'Tabletop cultural reskin', 'homebrew-design': 'Homebrew design', 'published-equipment': 'Published equipment'}
                provenance_text = kinds[provenance['kind']] + '. ' + provenance['changes']
                if provenance['base_catalog_id']:
                    provenance_text += '\nPublished base: ' + records[provenance['base_catalog_id']]['name']
                sections.append({'title': 'Provenance', 'text': provenance_text})
                standard = recipe_item['source_value_cp'] if recipe_item.get('source_value_cp') is not None else recipe_item['price_cp']
                price_text = number_text(Decimal(standard) / 100) + ' gp. Same reference price at every shop; the DM decides adjustments.'
                if recipe_item.get('source_value_cp') is None:
                    price_text += ' This is a guide estimate, not a published price.'
                sections.append({'title': 'Standard guide price', 'text': price_text})
                sections.append({'title': 'Crafttable availability', 'text': 'This item has a local Crafttable definition. It is not mapped to an Arms and Equipment catalog entry and cannot be transferred to that app yet.'})
                source_urls = list(dict.fromkeys(inline['source_urls'] + [recipe_item['source_url']]))
                cards[local_id] = {'name': recipe_item['name'], 'ruleset': recipe_item['ruleset'], 'sections': sections, 'source_urls': source_urls, 'provenance': dict(provenance)}
                continue
            item = records[catalog_id]
            if catalog_id in cards:
                raise ValueError('Duplicate offline card identity: ' + catalog_id)
            sections, source_urls = [], []
            def add(title, value):
                text = readable(value)
                if text and not any(row['title'] == title and row['text'] == text for row in sections):
                    sections.append({'title': title, 'text': text})
            def source(url):
                if isinstance(url, str) and url.startswith('https://') and url not in source_urls:
                    source_urls.append(url)
            source(recipe_item['source_url'])
            source(item.get('provenance', {}).get('permanent_url'))
            basic = ['Rules: ' + ('BG3' if item['ruleset'] == 'bg3' else 'D&D 2024'), 'Type: ' + item['type'].replace('-', ' ')]
            if item.get('rarity'):
                basic.append('Rarity: ' + item['rarity'])
            if item.get('requires_attunement') is not None:
                basic.append('Attunement: ' + ('Required' if item['requires_attunement'] else 'Not required'))
            add('Item', '\n'.join(basic))
            if recipe_item.get('unit_note'):
                add('Crafttable supply unit', recipe_item['unit_note'])
            clarification = ITEM_CLARIFICATIONS['records'].get(catalog_id, {})
            corrected = clarification.get('description')
            if corrected:
                add('Rules and description', corrected['text'])
                for url in corrected['source_urls']: source(url)
            else:
                add('Rules and description', item.get('description', ''))
            if catalog_id.endswith('-plus-1') and catalog_id[:-7] in records:
                add('Ordinary equipment handling', records[catalog_id[:-7]].get('description', ''))
            mechanics = item.get('mechanics', {})
            weapon = mechanics.get('weapon')
            if weapon:
                weapon_fields = ['Category: ' + ('Simple' if weapon['is_simple'] else 'Martial'), 'Base damage: ' + weapon['damage_dice'] + ' ' + weapon['damage_type'].title()]
                if weapon.get('range'):
                    weapon_fields.append('Range: ' + str(weapon['range']) + '/' + str(weapon.get('long_range') or weapon['range']) + ' ft')
                else:
                    weapon_fields.append('Normal melee reach: 5 ft; apply Reach if listed below. Thrown ranges, when present, are listed with the Thrown property.')
                if catalog_id.endswith('-plus-1'):
                    weapon_fields.append('Magic bonus: +1 to attack rolls and damage rolls made with this weapon.')
                add('Weapon profile', '\n'.join(weapon_fields))
                add('Weapon proficiency and mastery', 'Add your Proficiency Bonus to attack rolls only if you have proficiency with this weapon. A mastery property requires a feature, such as Weapon Mastery, that unlocks that property for you.')
            armor = mechanics.get('armor')
            if armor:
                is_shield = armor.get('name') == 'Shield'
                bonus = 1 if catalog_id.endswith('-plus-1') else 0
                formula = str(armor['ac_base'] + bonus)
                if armor['ac_add_dexmod']:
                    formula += ' + Dexterity modifier'
                    if armor.get('ac_cap_dexmod') is not None:
                        formula += ' (Dexterity modifier maximum ' + str(armor['ac_cap_dexmod']) + ')'
                armor_fields = [('Shield bonus: +' + formula + ' AC (+2 normal shield' + (', +1 magic)' if bonus else ')')) if is_shield else 'Armor Class: ' + formula, 'Stealth: ' + ('Disadvantage on Dexterity (Stealth) checks' if armor['grants_stealth_disadvantage'] else 'No armor-imposed Disadvantage')]
                if armor.get('strength_score_required'):
                    armor_fields.append('Strength requirement: ' + str(armor['strength_score_required']) + '; Speed is reduced by 10 ft if your Strength is lower.')
                add('Armor profile', '\n'.join(armor_fields))
                if is_shield:
                    add('Shield use', 'You gain the Armor Class benefit of a shield only if you have shield training. Hold the shield to gain its AC bonus. You benefit from only one shield at a time. Don or doff it with the Utilize action.')
                else:
                    add('Armor training', 'Without the appropriate armor training, wearing Light, Medium or Heavy armor imposes Disadvantage on D20 Tests involving Strength or Dexterity and prevents spellcasting. You can wear only one suit of armor at a time.')
            for prop in mechanics.get('properties', []):
                value = prop.get('property') or {}
                if not value.get('name'):
                    continue
                detail = (prop.get('assignment') or {}).get('detail')
                title = ('Mastery: ' if value.get('type') == 'Mastery' else 'Property: ') + value['name']
                add(title, ('Specific value: ' + str(detail) + '\n' if detail is not None else '') + value.get('desc', ''))
            source_fields = mechanics.get('source_fields') or {}
            weight = source_fields.get('weight')
            if weight is not None:
                add('Weight', number_text(weight) + ' lb')
            for name, content in supplements.items():
                extra = content.get('records', {}).get(catalog_id)
                if extra is None:
                    continue
                if isinstance(extra, dict) and 'text' in extra:
                    add(extra.get('label', 'Source rules'), extra['text']); source(extra.get('url'))
                elif isinstance(extra, dict) and 'fields' not in extra:
                    # Armor facts use a different structure; keep effects and inherited base visible.
                    if extra.get('effects'): add('Additional armor rules', extra['effects'])
                    source(content.get('source'))
                else:
                    for section in extra if isinstance(extra, list) else [extra]:
                        add(section.get('label', 'Additional rules'), '\n\n'.join(str(label) + ': ' + str(value) for label, value in section.get('fields', {}).items()))
                        source(section.get('source'))
            if item['ruleset'] == 'bg3':
                variants = mechanics.get('bg3_template_variants', [])
                if any(str(row.get('facts', {}).get('type', '')).lower() == 'coatings' for row in variants):
                    add('Shared coating rules', COATING_RULES)
                    source(COATING_RULES_SOURCE)
                    source(COATING_THROW_SOURCE)
                for note in clarification.get('notes', []):
                    add(note['title'], note['text'])
                    source(note['source_url'])
            if recipe_item.get('source_value_cp') is not None:
                add('Published value', format(recipe_item['source_value_cp'] / 100, '.2f').rstrip('0').rstrip('.') + ' gp. Published reference value; the DM decides any adjustment.')
            standard = recipe_item['source_value_cp'] if recipe_item.get('source_value_cp') is not None else recipe_item['price_cp']
            add('Standard guide price', format(standard / 100, '.2f').rstrip('0').rstrip('.') + ' gp. Same reference price at every shop; the DM decides adjustments.' + (' This is a guide estimate, not a published price.' if recipe_item.get('source_value_cp') is None else ''))
            # Preserve direct source identity without leaking internal audit status into the card.
            if item['ruleset'] == 'dnd-2024':
                source(EQUIPMENT); source('https://www.dndbeyond.com/srd')
            else:
                for ref in item.get('research_metadata', {}).get('source_refs', []): source(ref.get('url'))
            cards[catalog_id] = {'name': item['name'], 'ruleset': item['ruleset'], 'sections': sections, 'source_urls': source_urls}
        payload = {'content_version': pack['content_version'], 'catalog_version': pack['source_catalog_version'], 'items': cards, 'attributions': [{'id': 'srd-5.2.1', 'text': ATTRIBUTION, 'source_url': 'https://www.dndbeyond.com/srd', 'license_url': 'https://creativecommons.org/licenses/by/4.0/legalcode'}], 'scope': 'Complete direct item rules and matching gameplay supplements from the packaged catalog. General rulebook chapters and unavailable dependencies are not implied.'}
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
        print(f'Built {len(cards)} offline item cards at {output}')
        return payload


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--catalog', type=Path, default=ROOT / 'builds/shared-item-catalog-latest.zip')
    parser.add_argument('--pack', type=Path, default=ROOT / 'catalog/crafting/crafting.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'outputs/crafting-item-details.json')
    args = parser.parse_args()
    build(args.catalog, json.loads(args.pack.read_text()), args.output)
