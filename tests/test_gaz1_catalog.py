"""Regression for GAZ1 dispositions, playable cards and price estimates."""
from decimal import Decimal
from copy import deepcopy
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from package_gaz1_catalog import AMBER, FIXTURE, GAZ2, GAZ7, SOURCE, TOA, add_records, source_records
from audit_armory_release_db import conversion_issues
from check_all_records import check_conversion_panels


class Gaz1CatalogTests(unittest.TestCase):
    def test_mark_of_amber_checks_room_citations_and_packages_only_reviewed_cards(self):
        root = ROOT / 'catalog'
        fixture = json.loads((root / AMBER.fixture_path).read_text())
        with tempfile.TemporaryDirectory() as directory, ZipFile(ROOT / 'builds/shared-item-catalog-latest.zip') as baseline:
            baseline.extractall(directory, json.loads(baseline.read('manifest.json'))['files'])
            target = Path(directory) / 'catalog'
            wrong_room = deepcopy(fixture)
            next(iter(wrong_room['records'].values()))['section'] = 'A different room'
            with self.assertRaisesRegex(ValueError, 'source locator mismatch'):
                add_records(root, target, wrong_room, AMBER)
            add_records(root, target, fixture, AMBER)
            with sqlite3.connect(target / 'indexes/items.sqlite3') as db:
                rows = [json.loads(payload) for (payload,) in db.execute(
                    'SELECT data_json FROM items WHERE source_id=?', (AMBER.source_id,))]
            self.assertEqual({r['id'] for r in rows}, fixture['records'].keys())
            self.assertEqual(len(rows), 10)
            by_name = {r['name']: r for r in rows}
            self.assertFalse(by_name['Grand Salon Magen Full Plate']['magic'])
            self.assertEqual(by_name['Grand Salon Magen Full Plate']['mechanics']['armor']['ac_base'], 18)
            self.assertEqual(by_name["Étienne's Floating Disk"]['structure']['capacity']['load_lb'], 3600)
            self.assertFalse(by_name['Camille’s Prophesying Cards']['magic'])
            self.assertIn('publication:mark-of-amber', {a['entity_id'] for a in by_name['Boar-Spear']['associations']})

    def test_tomb_batch_preserves_variant_rules_and_scope(self):
        root = ROOT / 'catalog'
        fixture = json.loads((root / TOA.fixture_path).read_text())
        with tempfile.TemporaryDirectory() as directory, ZipFile(ROOT / 'builds/shared-item-catalog-latest.zip') as baseline:
            baseline.extractall(directory, json.loads(baseline.read('manifest.json'))['files'])
            target = Path(directory) / 'catalog'
            add_records(root, target, fixture, TOA)
            add_records(root, target, fixture, TOA)
            with sqlite3.connect(target / 'indexes/items.sqlite3') as db:
                rows = {row['name']: row for (payload,) in db.execute(
                    'SELECT data_json FROM items WHERE source_id=?', (TOA.source_id,))
                    for row in [json.loads(payload)]}
                self.assertEqual(set(rows), {'Yklwa', 'Bob', 'Scorpion Armor'})
                self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])

            yklwa = rows['Yklwa']
            self.assertIn('culture:chultan', {a['entity_id'] for a in yklwa['associations']})
            self.assertNotIn('setting:mystara', {a['entity_id'] for a in yklwa['associations']})
            self.assertEqual(yklwa['access']['proficiency_interactions'][0]['any_of'],
                             ['weapon:yklwa', 'weapon-category:simple'])
            weapon = yklwa['mechanics']['weapon']
            self.assertEqual((weapon['damage_dice'], weapon['range'], weapon['long_range']), ('1d8', 10, 30))
            self.assertEqual({prop['property']['name'] for prop in yklwa['mechanics']['properties']},
                             {'Thrown', 'Sap'})
            bob = rows['Bob']
            self.assertEqual(bob['base_item_id'], 'open5e-srd-2024:srd-2024_battleaxe')
            self.assertIn('checks to swim', bob['mechanics']['tabletop_profile']['fields']['Special powers'])
            scorpion = rows['Scorpion Armor']
            self.assertTrue(scorpion['requires_attunement'])
            self.assertFalse(scorpion['mechanics']['armor']['grants_stealth_disadvantage'])
            self.assertIn('don or doff', scorpion['mechanics']['tabletop_profile']['fields']['Curse'])
            self.assertIn('10d10 + 45', scorpion['presentation']['tldr'])

    def test_gaz2_rejects_queued_items_and_incorrect_counterpart_rarity(self):
        root = ROOT / 'catalog'
        fixture = json.loads((root / 'settings/mystara/gaz2-2024.json').read_text())
        with tempfile.TemporaryDirectory() as directory, ZipFile(ROOT / 'builds/shared-item-catalog-latest.zip') as baseline:
            files = json.loads(baseline.read('manifest.json'))['files']
            baseline.extractall(directory, files)
            target = Path(directory) / 'catalog'
            items, _ = source_records(root, target, GAZ2)
            queued_id = next(i for i in items if i not in fixture['records'])
            oil_id = next(i for i, record in fixture['records'].items() if record['name'] == 'Dendan Oil')
            with self.assertRaisesRegex(ValueError, 'disposition and packaged item IDs differ'):
                add_records(root, target, {'records': {**fixture['records'], queued_id: {}}}, GAZ2)
            wrong_rarity = deepcopy(fixture)
            wrong_rarity['records'][oil_id]['rarity'] = 'rare'
            with self.assertRaisesRegex(ValueError, 'counterpart edition or rarity'):
                add_records(root, target, wrong_rarity, GAZ2)
            with sqlite3.connect(target / 'indexes/items.sqlite3') as db:
                gaz2_ids = {row[0] for row in db.execute('SELECT id FROM items WHERE source_id=?', (GAZ2.source_id,))}
                self.assertNotIn(queued_id, gaz2_ids)

    def test_preview_provenance_and_reapplying_a_book(self):
        root = ROOT / 'catalog'
        fixture = json.loads((root / 'settings/mystara/gaz7-2024.json').read_text())
        with tempfile.TemporaryDirectory() as directory, ZipFile(ROOT / 'builds/shared-item-catalog-latest.zip') as baseline:
            baseline.extractall(directory, json.loads(baseline.read('manifest.json'))['files'])
            target = Path(directory) / 'catalog'
            add_records(root, target, fixture, GAZ7)
            add_records(root, target, fixture, GAZ7)
            with sqlite3.connect(target / 'indexes/items.sqlite3') as db:
                rows = {i: json.loads(payload) for i, payload in db.execute(
                    'SELECT id, data_json FROM items WHERE source_id=?', (GAZ7.source_id,))}
                self.assertEqual(set(rows), fixture['records'].keys())
                self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
            sources = json.loads((target / 'sources.json').read_text())
            self.assertEqual(sum(row['id'] == GAZ7.source_id for row in sources), 1)
            for item in rows.values():
                self.assertEqual(item['provenance']['locator']['preview_pdf_page'], 6)
                self.assertIn('publisher preview', item['research_metadata']['verification_scope'])

    def test_rendered_conversion_regressions(self):
        item_id = f'{SOURCE}:a16a97ffee1151ec'
        profile = json.loads(FIXTURE.read_text())['records'][item_id]
        prices = {item_id: {'base_cost_gp': '2000', 'base_buy_gp': '5000', 'base_sell_gp': '800'}}
        screen = {
            'text': 'Base cost\n2000 gp\nBase buy\n5000 gp\nBase sell\n800 gp',
            'rulesVisible': True, 'mismatchedRules': [], 'links': [profile['rules_source']],
        }
        with tempfile.TemporaryDirectory() as directory:
            capture = Path(directory) / 'capture.jsonl'
            row = {'expected': item_id, 'screen': screen}
            capture.write_text('{}\n' + json.dumps(row) + '\n')
            self.assertEqual(check_conversion_panels(capture, {item_id: profile}, prices)['findings'], [])
            screen.update(rulesVisible=False, mismatchedRules=['Charges'], links=[],
                          text=screen['text'].replace('800 gp', '8000 gp') + '\nAdaptation needed')
            capture.write_text('{}\n' + json.dumps(row) + '\n')
            findings = check_conversion_panels(capture, {item_id: profile}, prices)['findings']
            self.assertEqual({finding['issue'] for finding in findings}, {
                'Playable panel absent or collapsed', 'Charges differs from the packaged rule',
                'Missing modern rules link', 'Base sell differs from the packaged value', 'Stale placeholder status',
            })

    def test_curated_prices_and_existing_catalog(self):
        fixture = json.loads(FIXTURE.read_text())
        expected = {
            'afb36ec80b09ef7b': ('4002', '10005', '1600.8'),
            'a16a97ffee1151ec': ('2000', '5000', '800'),
            '4ef9c3f5723ace5f': ('2000', '5000', '800'),
            '4b28d164c0ae8d89': ('4015', '10037.5', '1606'),
            '88819c8fd5d6809d': ('40000', '100000', '16000'),
        }
        with tempfile.TemporaryDirectory() as directory, ZipFile(ROOT / 'builds/shared-item-catalog-latest.zip') as baseline:
            files = json.loads(baseline.read('manifest.json'))['files']
            baseline.extractall(directory, files)
            catalog = Path(directory) / 'catalog'
            with sqlite3.connect(catalog / 'indexes/items.sqlite3') as db:
                original_ids = {row[0] for row in db.execute('SELECT id FROM items WHERE source_id<>?', (SOURCE,))}
            add_records(ROOT / 'catalog', catalog, fixture)
            with sqlite3.connect(catalog / 'indexes/items.sqlite3') as db:
                ids = {row[0] for row in db.execute('SELECT id FROM items')}
                self.assertEqual(ids, original_ids | fixture['records'].keys())
                self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
                rows = dict(db.execute('SELECT id, data_json FROM items WHERE source_id=?', (SOURCE,)))
            prices = json.loads((catalog / 'supplements/item-prices.json').read_text())['records']
            for suffix, values in expected.items():
                item_id = f'{SOURCE}:{suffix}'
                price = prices[item_id]
                self.assertEqual(tuple(price[f'base_{kind}_gp'] for kind in ('cost', 'buy', 'sell')), values)
                self.assertEqual(price['policy'], 'bg3-style-v1')
                self.assertTrue(price['appraisal_only'])
                self.assertTrue(json.loads(rows[item_id])['magic'])
            details = json.loads((catalog / 'supplements/curated-item-details.json').read_text())['records']
            source_items, _ = source_records(ROOT / 'catalog', catalog)
            self.assertEqual(set(rows), fixture['records'].keys())
            required_types = {'weapon', 'shield', 'armor', 'potion', 'scroll', 'wand', 'ring', 'wondrous-item',
                              'structure', 'construction-component', 'poison'}
            self.assertTrue(required_types <= {json.loads(row)['type'] for row in rows.values()})
            for item_id, original in source_items.items():
                source = original['mechanics']['reference_metadata']
                disposition = source['armory_disposition']
                if disposition == 'duplicate-source-reference':
                    self.assertIn(source['armory_link_target'], rows)
                if not disposition.startswith('2024-'):
                    self.assertNotIn(item_id, rows)
                    continue
                with self.subTest(item_id=item_id):
                    item = json.loads(rows[item_id])
                    record = fixture['records'][item_id]
                    price = prices[item_id]
                    fields = details[item_id][0]['fields']
                    self.assertEqual(item['mechanics']['tabletop_profile']['fields'], fields)
                    self.assertEqual(item['ruleset'], 'dnd-2024')
                    self.assertIn('Creative use', fields)
                    self.assertTrue(item['research_metadata']['source_page_verified'])
                    for amount in ('base_cost_gp', 'base_buy_gp', 'base_sell_gp'):
                        self.assertGreater(Decimal(price[amount]), 0)
                    if item['type'] == 'weapon':
                        self.assertTrue({'Damage', 'Range', 'Activation', 'Attack bonus'} <= fields.keys())
                    if item['type'] == 'armor':
                        self.assertTrue({'Armor class', 'Training', 'Stealth disadvantage'} <= fields.keys())
                    if item['type'] in ('structure', 'construction-component'):
                        self.assertTrue({'Construction', 'Defenses'} <= fields.keys())
                        self.assertEqual(price['policy'], 'construction-appraisal')
                    if 'structure' in item:
                        self.assertEqual(price['base_cost_gp'], item['structure']['construction']['cost_gp'])
                    if 'counterpart' in record:
                        self.assertIn(record['counterpart'], original_ids)
                        self.assertEqual(details[item_id][0]['related_item']['id'], record['counterpart'])
                    self.assertEqual(conversion_issues(item, details[item_id], price, ids), [])

            sword = f'{SOURCE}:27cdce0f822ed6d3'
            panels = deepcopy(details[sword])
            panels[0]['fields'].pop('Damage')
            panels[0]['related_item']['id'] = 'missing'
            issues = conversion_issues(json.loads(rows[sword]), panels, prices[sword], ids)
            self.assertEqual(len(issues), 2)
            self.assertTrue(any('counterpart' in issue for issue in issues))

            construction = f'{SOURCE}:fc1e717e425a2420'
            bad_price = {**prices[construction], 'policy': 'bg3-style-v1', 'base_cost_gp': '1'}
            issues = conversion_issues(json.loads(rows[construction]), details[construction], bad_price, ids)
            self.assertEqual(len(issues), 3)
            self.assertTrue(any('merchant policy' in issue for issue in issues))
