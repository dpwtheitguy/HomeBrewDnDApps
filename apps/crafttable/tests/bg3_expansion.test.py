#!/usr/bin/env python3
"""BG3 batch regressions: independent expected recipes, evidence and play paths."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / 'catalog/crafting/bg3-expansion-2026-11-18.json'
NODE = shutil.which('node') or '/home/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
# Hand-checked against the pinned Alchemy and individual item pages, not derived
# from the recipe rows under test. Each brew consumes one named extract and one
# permitted interchangeable extract and produces one finished item.
RECIPES = {
    'speed': ('bg3-wiki:3792', 'bg3:hyena-ashes', 'salt'),
    'invisibility': ('bg3-wiki:3790', 'bg3:imp-ashes', 'essence'),
    'animal-speaking': ('bg3-wiki:3789', 'bg3:acorn-essence', 'salt'),
    'mind-reading': ('bg3-wiki:8440', 'bg3:mergrass-suspension', 'sublimate'),
    'feather-fall': ('bg3-wiki:8435', 'bg3:autumn-sublimate', 'essence'),
    'superior-healing': ('bg3-wiki:8769', 'bg3:musk-creeper-salts', 'suspension'),
    'oil-accuracy': ('bg3-wiki:12161', 'bg3:daggerroot-ashes', 'salt'),
    'oil-bane': ('bg3-wiki:13034', 'bg3:tumour-vitriol', 'sublimate'),
    'basic-poison': ('bg3-wiki:3776', 'bg3:bonecap-vitriol', 'ash'),
    'simple-toxin': ('bg3-wiki:8510', 'bg3:bullywug-suspension', 'sublimate'),
}


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


class Bg3ExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = json.loads((ROOT / 'catalog/crafting/crafting.json').read_text())
        cls.ledger = json.loads(LEDGER.read_text())
        cls.items = {row['id']: row for row in cls.pack['items']}
        cls.recipes = {row['id']: row for row in cls.pack['recipes']}
        cls.processes = {row['id']: row for row in cls.pack['processes']}
        cls.details_builder = load('bg3_details', 'scripts/build_crafting_details.py')
        with tempfile.TemporaryDirectory() as td:
            cls.cards = cls.details_builder.build(ROOT / 'builds/shared-item-catalog-latest.zip', cls.pack, Path(td) / 'details.json')['items']

    def test_ten_finished_outputs_are_distinct_from_eight_extraction_dependencies(self):
        rows = self.ledger['finished_craftables']
        self.assertEqual({r['recipe_id'] for r in rows}, {'recipe:brew-' + slug for slug in RECIPES})
        self.assertEqual(len(rows), 10)
        self.assertEqual(len(self.ledger['extraction_dependencies']), 8)
        self.assertEqual(len(self.ledger['new_recipes']), 18)
        self.assertEqual(len(self.pack['recipes']), 135)
        self.assertEqual(len(self.pack['items']), 156)
        self.assertEqual(len(self.cards), 149)

    def test_existing_records_survive_append_only_import_byte_for_byte(self):
        for collection in ('items', 'recipes', 'processes', 'shops'):
            current = {r['id']: r for r in self.pack[collection]}
            for row_id, expected in self.ledger['baseline'][collection].items():
                with self.subTest(collection=collection, row_id=row_id):
                    actual = hashlib.sha256(json.dumps(current[row_id], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                    self.assertEqual(actual, expected)

    def test_each_source_recipe_has_exact_ingredients_quantity_and_identity(self):
        for slug, (catalog_id, specific, tag) in RECIPES.items():
            with self.subTest(recipe=slug):
                recipe = self.recipes['recipe:brew-' + slug]
                self.assertEqual(recipe['ruleset'], 'bg3')
                self.assertEqual(recipe['inputs'], [{'item_id': specific, 'quantity': 1}, {'tag': tag, 'quantity': 1}])
                self.assertEqual(len(recipe['outputs']), 1)
                self.assertEqual(recipe['outputs'][0]['quantity'], 1)
                self.assertEqual(self.items[recipe['outputs'][0]['item_id']]['catalog_item_id'], catalog_id)
                self.assertEqual(self.processes[recipe['process_id']]['duration_hours'], 0)
                self.assertEqual(recipe['requirements'], [])

    def test_each_added_extraction_consumes_three_raw_materials_for_one_extract(self):
        for row in self.ledger['extraction_dependencies']:
            recipe = self.recipes[row['recipe_id']]
            self.assertEqual(recipe['inputs'], [{'item_id': row['raw_item_id'], 'quantity': 3}])
            self.assertEqual(recipe['outputs'], [{'item_id': row['extract_item_id'], 'quantity': 1}])
            self.assertIn('raw', self.items[row['raw_item_id']]['tags'])
            self.assertIn('extract', self.items[row['extract_item_id']]['tags'])

    def test_pinned_sources_are_locally_complete_and_content_hashes_match(self):
        titles = set()
        for source in self.ledger['sources']:
            cache = ROOT / source['local_cache']
            self.assertTrue(cache.is_file(), source['title'])
            data = json.loads(cache.read_text())
            revision = data['revisions'][0]
            text = revision['slots']['main']['content']
            self.assertEqual(revision['revid'], source['revision'])
            self.assertEqual(data['pageid'], source['page_id'])
            self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), source['sha256'])
            self.assertEqual(data['sha256'], source['sha256'])
            self.assertIn('oldid=' + str(source['revision']), source['permanent_url'])
            titles.add(source['title'])
        for row in self.ledger['finished_craftables'] + self.ledger['extraction_dependencies']:
            self.assertTrue(set(row['source_titles']) <= titles, row)

    def test_trade_level_source_footnote_is_not_invented_as_a_crafting_level_gate(self):
        source = next(row for row in self.ledger['sources'] if row['title'] == 'Alchemy')
        page = json.loads((ROOT / source['local_cache']).read_text())['revisions'][0]['slots']['main']['content']
        self.assertIn('Craft level means here the level requirement for buying the alchemical ingredient.', page)
        for row in self.ledger['new_recipes']:
            recipe = self.recipes[row['id']]
            self.assertNotIn('minimum_level', recipe)
            self.assertNotIn('level_required', recipe)
            self.assertEqual(recipe['requirements'], [])

    def test_native_raw_crafting_batches_shortages_protection_and_cross_mode_controls(self):
        script = r'''
const assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
const root=process.argv[1],pack=JSON.parse(fs.readFileSync(path.join(root,'catalog/crafting/crafting.json')));
const batch=JSON.parse(fs.readFileSync(path.join(root,'catalog/crafting/bg3-expansion-2026-11-18.json')));
const engine=require(path.join(root,'shared/crafting/engine.js')).create(pack);
const raw=pack.items.filter(item=>item.ruleset==='bg3'&&item.tags.includes('raw'));
for(const row of batch.finished_craftables){
 for(const count of [1,2]){
  const state=engine.fresh();raw.forEach(item=>state.inventory[item.id]=12);
  const before=JSON.stringify(state),plan=engine.plan(row.recipe_id,state,count);
  assert.equal(plan.ready,true,row.recipe_id);assert.equal(plan.hours,0);
  const next=engine.craft(state,row.recipe_id,count);
  assert.equal(next.inventory[row.item_id],count);assert.equal(next.projects.length,0);
  assert.equal(raw.reduce((total,item)=>total+(12-(next.inventory[item.id]||0)),0),6*count);
  assert.equal(JSON.stringify(state),before);engine.validate(JSON.parse(JSON.stringify(next)));
 }
 const empty=engine.fresh(),untouched=JSON.stringify(empty);
 assert.throws(()=>engine.craft(empty,row.recipe_id));assert.equal(JSON.stringify(empty),untouched);
 const protectedState=engine.fresh();raw.forEach(item=>protectedState.inventory[item.id]=12);
 protectedState.protected_items=raw.map(item=>item.id);
 assert.equal(engine.plan(row.recipe_id,protectedState).ready,false);
 assert.throws(()=>engine.craft(protectedState,row.recipe_id));
 const dnd=engine.fresh();dnd.mode='dnd-2024';dnd.inventory={'supplies:herbal':100};dnd.requirements=['Herbalism Kit'];
 assert.equal(engine.plan(row.recipe_id,dnd).ready,false);
 assert.throws(()=>engine.plan(row.recipe_id,dnd,1,{choices:{[row.generic_tag]:'supplies:herbal'}}));
}
// Conversely, native BG3 stock cannot satisfy official tabletop potion materials.
const bg3=engine.fresh();raw.forEach(item=>bg3.inventory[item.id]=100);bg3.requirements=['Herbalism Kit'];
assert.equal(engine.plan('recipe:brew-srd-healing',bg3).ready,false);
console.log('Ten outputs craft from raw for one/two batches; empty/protected/cross-mode controls reject.');
'''
        result = subprocess.run([NODE, '-e', script, str(ROOT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_full_cards_retain_source_backed_powers_and_exclusions(self):
        # Independent acceptance phrases chosen after reading pinned item,
        # condition, coating and action pages. Not an all-word transcription test.
        expected = {
            'bg3-wiki:3792': ['Bonus Action', '3 turns', '+2 AC', '+30 ft', 'Dexterity', 'Honour Mode', 'Extra Attack', 'Lethargic', 'Reactions', 'Concentration'],
            'bg3-wiki:3790': ['Bonus Action', '10 turns', '60 ft', '3 ft radius', 'Advantage', 'disadvantage', 'Wet', 'taking damage'],
            'bg3-wiki:3789': ['Bonus Action', 'Long Rest', 'understand and communicate with beasts', 'Throwing the potion does not apply'],
            'bg3-wiki:8440': ['Bonus Action', 'Long Rest', 'dialogue', 'Throwing the potion does not apply', 'ability check', 'NPC hostile', 'actually uses Intelligence'],
            'bg3-wiki:8435': ['Bonus Action', '10 turns', '60 ft', '3 ft', 'falling damage', 'Prone'],
            'bg3-wiki:8769': ['Bonus Action', '8d4 + 8', 'Burning', 'Action', '60 ft', '3 ft-radius', 'impact damage', 'before healing'],
            'bg3-wiki:12161': ['Bonus Action', '+2', 'No added damage', '10 turns', 'Throwing the coated weapon gives no attack bonus', 'both weapons'],
            'bg3-wiki:13034': ['Bonus Action', 'DC 11 Charisma', '2 turns', '1d4', 'One target per attack', 'Throwing the bottle does not apply'],
            'bg3-wiki:3776': ['Bonus Action', 'DC 11 Constitution', 'end of each turn', '2 turns', '60 ft', '3 ft', 'cloud itself causes no damage'],
            'bg3-wiki:8510': ['Bonus Action', 'DC 11 Constitution', '1d4 Poison', 'next turn', 'One target per attack', '60 ft', 'Both can apply', 'Dwarven Resilience'],
        }
        for item_id, phrases in expected.items():
            card = self.cards[item_id]
            text = '\n'.join(row['text'] for row in card['sections'])
            for phrase in phrases:
                with self.subTest(item=item_id, phrase=phrase): self.assertIn(phrase, text)
            self.assertIn('BG3', text)
            self.assertTrue(any('oldid=' in url for url in card['source_urls']))
            self.assertNotIn('source-transcription-unverified', text)
        mind_reading = self.cards['bg3-wiki:8440']
        self.assertIn('https://bg3.wiki/w/index.php?oldid=328589', mind_reading['source_urls'])
        dialogue = next(row['text'] for row in mind_reading['sections'] if row['title'] == 'Dialogue checks and risk')
        self.assertNotIn('spell slot', dialogue.lower())
        self.assertNotIn('requires concentration', dialogue.lower())
        animal = self.cards['bg3-wiki:3789']
        self.assertIn('https://bg3.wiki/w/index.php?oldid=437010', animal['source_urls'])
        communication = next(row['text'] for row in animal['sections'] if row['title'] == 'Speak with Animals')
        self.assertNotIn('all creatures', communication)
        for item_id in ['bg3-wiki:3776', 'bg3-wiki:8510', 'bg3-wiki:12161', 'bg3-wiki:13034']:
            text = '\n'.join(row['text'] for row in self.cards[item_id]['sections'])
            for phrase in ['both weapons', 'other set requires another dose', 'dipping', '10 turns']:
                self.assertIn(phrase, text)
            self.assertIn('https://bg3.wiki/w/index.php?oldid=438130', self.cards[item_id]['source_urls'])

    def test_replacement_healing_has_independent_source_evidence_for_each_activation(self):
        source = next(row for row in self.ledger['sources'] if row['title'] == 'Potion of Superior Healing')
        page = json.loads((ROOT / source['local_cache']).read_text())['revisions'][0]['slots']['main']['content']
        for marker in ['usage cost = bonus action', 'DamageText|8d4+8|Healing', 'Remove {{Cond|Burning}}', '{{r|action}}', '{{SAI|Throw}}', '{{Range|ranged}}', 'area range ft = 3']:
            self.assertIn(marker, page)
        text = '\n'.join(row['text'] for row in self.cards['bg3-wiki:8769']['sections'])
        self.assertIn('Throw: Action.', text)
        self.assertIn('8d4 + 8 healing', text)
        # Flying remains in the shared Armory catalog, but not in this accepted
        # crafting batch while its exact thrown footprint is unresolved.
        self.assertNotIn('recipe:brew-flying', self.recipes)
        self.assertNotIn('bg3-wiki:8922', self.cards)

    def test_raw_petals_detail_does_not_bypass_the_required_extract(self):
        card = self.cards['bg3-wiki:13641']
        description = next(row['text'] for row in card['sections'] if row['title'] == 'Rules and description')
        self.assertIn('prepare one Salts of Musk Creeper', description)
        self.assertIn('salts with any Suspension', description)
        self.assertNotIn('Extract three petals to make a Potion', description)
        self.assertIn('https://bg3.wiki/w/index.php?oldid=425052', card['source_urls'])

    def test_numeric_display_does_not_leak_source_decimal_padding(self):
        self.assertEqual(self.details_builder.number_text('65.000'), '65')
        self.assertEqual(self.details_builder.number_text('0.1250'), '0.125')


if __name__ == '__main__':
    unittest.main()
