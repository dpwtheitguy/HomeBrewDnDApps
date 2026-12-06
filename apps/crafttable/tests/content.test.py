#!/usr/bin/env python3
"""Recipe onboarding regressions grounded in the reviewed source routes."""
from copy import deepcopy
from decimal import Decimal
import importlib.util
import json
import math
import sys
from pathlib import Path
import sqlite3
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts'))
from shared_content_tools import open_database


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


validation = load('crafting_validation', 'scripts/validate_crafting.py')
details = load('crafting_details', 'scripts/build_crafting_details.py')


class RecipeContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = json.loads((ROOT / 'catalog/crafting/crafting.json').read_text())
        with ZipFile(ROOT / 'builds/shared-item-catalog-latest.zip') as archive, tempfile.TemporaryDirectory() as td:
            manifest = json.loads(archive.read('manifest.json'))
            with sqlite3.connect(archive.extract(manifest['database'], td)) as db:
                cls.catalog = {row['id']: row for (raw,) in db.execute('SELECT data_json FROM items') for row in [json.loads(raw)]}
            cls.icons = {Path(n).stem for n in archive.namelist() if n.startswith('catalog/images/types/') and n.endswith('.svg')}
        cls.ids = set(cls.catalog)
        cls.recipes = {r['id']: r for r in cls.pack['recipes']}
        cls.items = {r['id']: r for r in cls.pack['items']}
        cls.processes = {r['id']: r for r in cls.pack['processes']}

    def validate(self, pack):
        return validation.validate_data(pack, self.ids, self.icons)

    def test_all_supported_mundane_weapon_and_armor_outputs_are_covered(self):
        expected = {row['id'] for row in self.catalog.values() if row['source_id'] == 'open5e-srd-2024' and not row['magic'] and (row['mechanics'].get('weapon') or (row['category'] == 'armor' and row['name'] != 'Shield'))}
        actual = {self.items[o['item_id']]['catalog_item_id'] for r in self.pack['recipes'] if r['category'] == 'Equipment' for o in r['outputs']}
        self.assertEqual(actual, expected)
        self.assertEqual(len(expected), 50)
        ledger = json.loads((ROOT / 'catalog/crafting/bg3-expansion-2026-11-18.json').read_text())
        expected_recipe_ids = set(ledger['baseline']['recipes']) | {row['id'] for row in ledger['new_recipes']}
        plus = json.loads((ROOT / 'catalog/crafting/plus-one-2026-11-19.json').read_text())
        self.assertEqual(set(self.recipes), expected_recipe_ids | set(plus['added_recipes']) | set(json.loads((ROOT / 'catalog/crafting/batches/special-gear-2026-11-19.json').read_text())['new_ids']['recipes']))
        self.assertEqual(sum(r['ruleset'] == 'dnd-2024' for r in self.pack['recipes']), 109)

    def test_source_tool_routes_positive_and_negative_controls(self):
        routes = {'spear': 'Smith’s Tools', 'javelin': 'Smith’s Tools', 'club': 'Woodcarver’s Tools', 'dart': 'Woodcarver’s Tools', 'longbow': 'Woodcarver’s Tools', 'whip': 'Leatherworker’s Tools', 'sling': 'Leatherworker’s Tools', 'hide-armor': 'Leatherworker’s Tools', 'padded-armor': 'Weaver’s Tools', 'musket': 'Tinker’s Tools', 'chain-mail': 'Smith’s Tools'}
        for slug, expected in routes.items():
            with self.subTest(slug=slug):
                self.assertEqual(self.recipes['recipe:make-' + slug]['requirements'], [expected])
        self.assertNotIn('Woodcarver’s Tools', self.recipes['recipe:make-spear']['requirements'])

    def test_material_expense_and_solo_time_match_source_list_prices(self):
        for recipe in self.pack['recipes']:
            if recipe['category'] != 'Equipment': continue
            with self.subTest(recipe=recipe['id']):
                item = self.items[recipe['outputs'][0]['item_id']]
                purchase = Decimal(str(self.catalog[item['catalog_item_id']]['mechanics']['source_fields']['cost']))
                self.assertEqual(sum(i['quantity'] for i in recipe['inputs']), int(purchase / 2))
                self.assertEqual(self.processes[recipe['process_id']]['duration_hours'], max(1, math.ceil(purchase / 10)) * 8)
                self.assertEqual(recipe['physical_materials_required'], int(purchase / 2) == 0)

    def test_zero_gp_never_means_no_physical_material_requirement(self):
        pack = deepcopy(self.pack)
        next(r for r in pack['recipes'] if r['id'] == 'recipe:make-spear')['physical_materials_required'] = False
        with self.assertRaisesRegex(ValueError, 'physical materials gate'): self.validate(pack)

    def test_missing_rendered_fields_are_rejected_without_jsonschema(self):
        for collection, key in [('items', 'icon'), ('items', 'summary'), ('items', 'unit'), ('recipes', 'category')]:
            with self.subTest(collection=collection, key=key):
                pack = deepcopy(self.pack); del pack[collection][0][key]
                with self.assertRaises(ValueError): self.validate(pack)

    def test_stock_and_markup_types_cannot_slip_through(self):
        for quantity in [-1, 0, '12', True, None]:
            pack = deepcopy(self.pack); pack['shops'][0]['core_quantity'] = quantity
            with self.subTest(quantity=quantity), self.assertRaises(ValueError): self.validate(pack)
        for markup in [float('inf'), float('nan'), True, 0, -1, '1.2']:
            pack = deepcopy(self.pack); pack['shops'][0]['price_multiplier'] = markup
            with self.subTest(markup=markup), self.assertRaises(ValueError): self.validate(pack)

    def test_orphan_icons_ids_cycles_and_cross_mode_substitutions_fail(self):
        for mutation in ['icon', 'catalog', 'cycle', 'mode']:
            pack = deepcopy(self.pack)
            if mutation == 'icon': pack['items'][0]['icon'] = 'missing-icon'
            if mutation == 'catalog': pack['items'][0]['catalog_item_id'] = 'missing-item'
            if mutation == 'cycle': next(r for r in pack['recipes'] if r['id'] == 'recipe:make-dagger')['inputs'] = [{'item_id': 'srd:dagger', 'quantity': 1}]
            if mutation == 'mode': next(r for r in pack['recipes'] if r['id'] == 'recipe:make-dagger')['inputs'] = [{'item_id': 'bg3:rogues', 'quantity': 1}]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): self.validate(pack)

    def test_source_values_and_guide_prices_preserve_provenance(self):
        self.assertEqual(self.items['bg3:rogues-salts']['source_value_cp'], 800)
        self.assertEqual(self.items['bg3:rogues-salts']['price_cp'], 1500)
        self.assertEqual(self.items['bg3:balsam-ashes']['source_value_cp'], 1300)
        self.assertIsNone(self.items['srd:battleaxe-plus-1']['source_value_cp'])

    def test_all_mapped_prices_match_packaged_armory_standard_guide_value(self):
        # Armory displays a universal guide value from base_cost_gp. Legacy buy/
        # sell estimates remain separately named source/economy metadata.
        with open_database(ROOT / 'builds/crafttable-companion-arms-and-equipment-debug.apk') as (db, manifest):
            prices = {row[0]: json.loads(row[1]) for row in db.execute('SELECT item_id,price_json FROM item_prices')}
        for item in self.pack['items']:
            if not item['catalog_item_id']:
                continue
            with self.subTest(item=item['id']):
                standard_cp = Decimal(prices[item['catalog_item_id']]['base_cost_gp']) * 100
                self.assertEqual(standard_cp, standard_cp.to_integral_value())
                effective_cp = item['source_value_cp'] if item['source_value_cp'] is not None else item['price_cp']
                self.assertEqual(effective_cp, int(standard_cp))

    def test_price_notes_describe_current_universal_shop_policy(self):
        for row in self.pack['items']:
            note = row.get('appraisal_note', '').casefold()
            with self.subTest(item=row['id']):
                self.assertNotIn('bargaining', note)
                self.assertNotIn('merchant modifiers', note)
                self.assertNotIn('persuasion', note)

    def test_offline_item_cards_keep_complete_assigned_rules_and_matching_effects(self):
        with tempfile.TemporaryDirectory() as td:
            payload = details.build(ROOT / 'builds/shared-item-catalog-latest.zip', self.pack, Path(td) / 'details.json')
        self.assertEqual(set(payload['items']), {i['catalog_item_id'] or i['id'] for i in self.pack['items'] if i['catalog_item_id'] or i.get('offline_card')})
        def text(item_id): return '\n'.join(s['text'] for s in payload['items'][item_id]['sections'])
        healing = text('bg3-wiki:3767')
        for phrase in ['Bonus Action', 'Burning', '60 ft', '3 ft-radius', '2d4 + 2']: self.assertIn(phrase, healing)
        axe = text('open5e-srd-2024:srd-2024_battleaxe-plus-1')
        for phrase in ['+1 to attack rolls and damage rolls', 'Constitution', 'Proficiency Bonus', 'Prone', '1d10']: self.assertIn(phrase, axe)
        plate = text('open5e-srd-2024:srd-2024_plate-armor')
        for phrase in ['Armor Class: 18', 'Strength requirement: 15', '10 ft', 'Disadvantage', '10 Minutes to Don']: self.assertIn(phrase, plate)
        self.assertNotIn('|', plate)
        self.assertNotIn('source-transcription-unverified', plate)


if __name__ == '__main__':
    unittest.main()
