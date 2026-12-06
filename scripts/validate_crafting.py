#!/usr/bin/env python3
"""Validate crafting display fields, quantities, dependencies and catalog assets.

The built-in checks run without optional packages. jsonschema adds independent
Draft 2020-12 validation when installed; no build silently skips essential checks.
"""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import sqlite3
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
_INLINE_SPEC = importlib.util.spec_from_file_location('crafting_inline_cards', Path(__file__).with_name('crafting_inline_cards.py'))
_INLINE_MODULE = importlib.util.module_from_spec(_INLINE_SPEC)
_INLINE_SPEC.loader.exec_module(_INLINE_MODULE)
validate_inline_card = _INLINE_MODULE.validate_inline_card


def fail(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def validate_data(data, catalog_ids, icon_names):
    fail(isinstance(data, dict) and data.get('schema_version') == 1, 'Unsupported content format')
    for key in ('content_version', 'source_catalog_version', 'pricing_note'):
        fail(isinstance(data.get(key), str) and data[key].strip(), f'Missing {key}')
    fail(data.get('currency') == 'gp', 'Currency must be gp')
    for collection in ('items', 'recipes', 'processes', 'shops'):
        fail(isinstance(data.get(collection), list) and bool(data[collection]), f'Missing {collection}')
        seen = set()
        for row in data[collection]:
            fail(isinstance(row, dict) and isinstance(row.get('id'), str) and row['id'], f'Invalid {collection} ID')
            fail(row['id'] not in seen, f'Duplicate ID {row["id"]}')
            seen.add(row['id'])
    items = {row['id']: row for row in data['items']}
    processes = {row['id']: row for row in data['processes']}
    recipes = {row['id']: row for row in data['recipes']}

    def text(row, keys):
        for key in keys:
            fail(isinstance(row.get(key), str) and row[key].strip(), f'{row["id"]}: missing {key}')

    def strings(row, key):
        value = row.get(key)
        fail(isinstance(value, list) and all(isinstance(x, str) and x.strip() for x in value) and len(set(value)) == len(value), f'{row["id"]}: invalid {key}')

    def source(row):
        fail(isinstance(row.get('source_url'), str) and row['source_url'].startswith('https://'), f'{row["id"]}: invalid source')

    for item in items.values():
        text(item, ('name', 'summary', 'icon', 'unit'))
        strings(item, 'tags')
        if 'unit_note' in item:
            fail(isinstance(item['unit_note'], str) and bool(item['unit_note'].strip()), f'{item["id"]}: invalid unit_note')
        source(item)
        fail(item.get('ruleset') in ('bg3', 'dnd-2024'), f'{item["id"]}: invalid ruleset')
        fail('catalog_item_id' in item and (item['catalog_item_id'] is None or item['catalog_item_id'] in catalog_ids), f'{item["id"]}: unresolved catalog ID')
        fail(integer(item.get('price_cp')), f'{item["id"]}: invalid appraisal')
        fail('source_value_cp' in item and (item['source_value_cp'] is None or integer(item['source_value_cp'])), f'{item["id"]}: invalid source value')
        fail(item.get('price_basis') in ('source-list-value', 'campaign-estimated-appraisal'), f'{item["id"]}: missing price basis')
        fail(item['icon'] in icon_names, f'{item["id"]}: unavailable icon {item["icon"]}')
        validate_inline_card(item, catalog_ids)
    card_keys = [item['catalog_item_id'] or item['id'] for item in items.values() if item['catalog_item_id'] or item.get('offline_card')]
    fail(len(card_keys) == len(set(card_keys)), 'Duplicate offline card identity')
    for process in processes.values():
        text(process, ('completion',))
        fail(integer(process.get('duration_hours')), f'{process["id"]}: invalid work hours')
        fail('check' in process and (process['check'] is None or isinstance(process['check'], dict)), f'{process["id"]}: invalid check')
        steps = process.get('steps')
        fail(isinstance(steps, list) and bool(steps), f'{process["id"]}: no process steps')
        for index, step in enumerate(steps, 1):
            fail(isinstance(step, dict) and type(step.get('order')) is int and step['order'] == index and isinstance(step.get('text'), str) and bool(step['text'].strip()), f'{process["id"]}: invalid ordered step')
    modifications = data.get('modifications', [])
    fail(isinstance(modifications, list), 'Modifications must be a list')
    mod_ids = set()
    for mod in modifications:
        fail(isinstance(mod, dict), 'Invalid modification')
        text(mod, ('id', 'name', 'changes'))
        fail(mod['id'] not in mod_ids, 'Duplicate modification ID')
        mod_ids.add(mod['id'])
        fail(integer(mod.get('version'), 1), mod['id'] + ': invalid version')
        strings(mod, 'compatible_item_ids'); strings(mod, 'requirements')
        fail(bool(mod['compatible_item_ids']) and all(i in items and items[i]['ruleset'] == 'dnd-2024' for i in mod['compatible_item_ids']), mod['id'] + ': invalid compatible armor IDs')
        fail(integer(mod.get('duration_hours'), 1) and integer(mod.get('price_delta_cp')), mod['id'] + ': invalid hours or price')
        weight = mod.get('weight_delta_lb')
        fail(type(weight) in (int, float) and math.isfinite(weight) and weight >= 0, mod['id'] + ': invalid weight')
        source(mod)
        fail(isinstance(mod.get('source_urls'), list) and bool(mod['source_urls']) and all(isinstance(u, str) and u.startswith('https://') for u in mod['source_urls']), mod['id'] + ': missing sources')
        fail(isinstance(mod.get('inputs'), list) and bool(mod['inputs']), mod['id'] + ': missing installation inputs')
        consumed = set()
        for row in mod['inputs']:
            fail(isinstance(row, dict) and row.get('item_id') in items and items[row['item_id']]['ruleset'] == 'dnd-2024' and integer(row.get('quantity'), 1), mod['id'] + ': invalid installation input')
            fail(row['item_id'] not in consumed, mod['id'] + ': duplicate installation input')
            consumed.add(row['item_id'])
        for field, title in [('steps', 'order'), ('rules', 'title')]:
            rows = mod.get(field)
            fail(isinstance(rows, list) and bool(rows), mod['id'] + ': missing ' + field)
            for index, row in enumerate(rows, 1):
                fail(isinstance(row, dict) and isinstance(row.get('text'), str) and bool(row['text'].strip()), mod['id'] + ': invalid ' + field)
                fail((type(row.get(title)) is int and row[title] == index) if title == 'order' else isinstance(row.get(title), str) and bool(row[title].strip()), mod['id'] + ': invalid ' + title)

    dependency = {item_id: set() for item_id in items}
    for recipe in recipes.values():
        text(recipe, ('name', 'category', 'process_id'))
        source(recipe)
        strings(recipe, 'requirements')
        fail(integer(recipe.get('version'), 1), f'{recipe["id"]}: missing version')
        fail(isinstance(recipe.get('changes'), str), f'{recipe["id"]}: missing changes')
        fail(type(recipe.get('physical_materials_required')) is bool, f'{recipe["id"]}: missing physical material policy')
        fail(recipe.get('ruleset') in ('bg3', 'dnd-2024') and recipe['process_id'] in processes, f'{recipe["id"]}: invalid ruleset/process')
        fail(isinstance(recipe.get('inputs'), list), f'{recipe["id"]}: missing inputs')
        fail(isinstance(recipe.get('outputs'), list) and bool(recipe['outputs']), f'{recipe["id"]}: missing outputs')
        input_ids = set()
        output_ids = []
        for field in ('inputs', 'outputs'):
            for row in recipe[field]:
                fail(isinstance(row, dict) and integer(row.get('quantity'), 1), f'{recipe["id"]}: invalid {field} quantity')
                fail(('item_id' in row) != ('tag' in row), f'{recipe["id"]}: ambiguous ingredient')
                if 'item_id' in row:
                    fail(row['item_id'] in items and items[row['item_id']]['ruleset'] == recipe['ruleset'], f'{recipe["id"]}: cross-mode or unresolved {field}')
                    if field == 'inputs': input_ids.add(row['item_id'])
                    else: output_ids.append(row['item_id'])
                else:
                    fail(field == 'inputs' and isinstance(row['tag'], str), f'{recipe["id"]}: output requires an item ID')
                    matched = {item['id'] for item in items.values() if item['ruleset'] == recipe['ruleset'] and row['tag'] in item['tags']}
                    fail(bool(matched), f'{recipe["id"]}: unresolved wildcard')
                    input_ids |= matched
        fail(len(output_ids) == len(set(output_ids)), f'{recipe["id"]}: repeated output')
        if recipe['ruleset'] == 'dnd-2024' and not recipe['inputs']:
            fail(recipe['physical_materials_required'], f'{recipe["id"]}: zero-expense item lacks physical materials gate')
        for output in output_ids: dependency[output] |= input_ids
    visited, active = set(), set()
    def visit(item_id):
        fail(item_id not in active, f'Recursive crafting cycle at {item_id}')
        if item_id in visited: return
        active.add(item_id)
        for child in dependency[item_id]: visit(child)
        active.remove(item_id); visited.add(item_id)
    for item_id in items: visit(item_id)
    for shop in data['shops']:
        text(shop, ('name', 'region', 'description'))
        strings(shop, 'tags')
        fail(bool(shop['tags']) and integer(shop.get('core_quantity'), 1), f'{shop["id"]}: invalid stock')
        if 'price_multiplier' in shop:
            fail(type(shop['price_multiplier']) in (int, float) and math.isfinite(shop['price_multiplier']) and shop['price_multiplier'] > 0, f'{shop["id"]}: invalid markup')
    return data


def validate(path=None):
    data = json.loads(Path(path or ROOT / 'catalog/crafting/crafting.json').read_text())
    schema_note = ''
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        pass
    else:
        Draft202012Validator(json.loads((ROOT / 'catalog/crafting/recipe.schema.json').read_text())).validate(data)
        schema_note = ' and JSON Schema'
    with tempfile.TemporaryDirectory() as td, ZipFile(ROOT / 'builds/shared-item-catalog-latest.zip') as archive:
        manifest = json.loads(archive.read('manifest.json'))
        with sqlite3.connect(archive.extract(manifest['database'], td)) as db:
            catalog_ids = {row[0] for row in db.execute('SELECT id FROM items')}
        icons = {Path(name).stem for name in archive.namelist() if name.startswith('catalog/images/types/') and name.endswith('.svg')}
    validate_data(data, catalog_ids, icons)
    print(f'Validated {len(data["items"])} items, {len(data["recipes"])} recipes and {len(data["shops"])} shops with required-field, reference, icon, dependency{schema_note} checks.')
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--pack', type=Path)
    validate(parser.parse_args().pack)
