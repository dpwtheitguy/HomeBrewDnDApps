#!/usr/bin/env python3
"""Full-roster +1 recipe, source inheritance and append-only acceptance."""
import importlib.util,json,unittest,tempfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('details',ROOT/'scripts/build_crafting_details.py');details=importlib.util.module_from_spec(spec);spec.loader.exec_module(details)
class PlusOne(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=json.loads((ROOT/'catalog/crafting/crafting.json').read_text());cls.items={i['id']:i for i in cls.p['items']};cls.processes={i['id']:i for i in cls.p['processes']}
  with tempfile.TemporaryDirectory() as td:cls.cards=details.build(ROOT/'builds/shared-item-catalog-latest.zip',cls.p,Path(td)/'cards.json')['items']
 def test_roster_and_costs(self):
  routes=[r for r in self.p['recipes'] if r['id'].startswith('recipe:enchant-')];self.assertEqual(len(routes),51)
  self.assertEqual(len({r['outputs'][0]['item_id'] for r in routes}),51)
  for r in routes:
   item=self.items[r['outputs'][0]['item_id']];card=self.cards[item['catalog_item_id']];suit='Armor profile' in [s['title'] for s in card['sections']] and 'shield' not in item['id'];cost=2000 if suit else 200
   self.assertEqual(r['inputs'][1],{'item_id':'supplies:magic','quantity':cost});self.assertEqual(self.processes[r['process_id']]['duration_hours'],400 if suit else 80)
   self.assertIn('Arcana',r['requirements']);self.assertNotIn('-plus-1',r['inputs'][0]['item_id']);self.assertEqual(r['outputs'][0]['quantity'],1)
 def test_cards_use_final_ac_and_explicit_bonus(self):
  def text(slug):return '\n'.join(s['text'] for s in self.cards['open5e-srd-2024:srd-2024_'+slug]['sections'])
  for phrase in ['1d8','1d10','+1 to attack rolls and damage rolls','Sap']:self.assertIn(phrase,text('longsword-plus-1'))
  for phrase in ['Armor Class: 19','Strength requirement: 15','10 Minutes to Don']:self.assertIn(phrase,text('plate-armor-plus-1'))
  shield=text('shield-plus-1');self.assertIn('Shield bonus: +3 AC',shield);self.assertIn('only if you have shield training',shield);self.assertNotIn('Armor Class: 3',shield);self.assertNotIn('prevents spellcasting',shield)
  for slug in ['shield','shield-plus-1']:
   self.assertIn('only if you have shield training',text(slug))
   self.assertIn('shield training',self.items['srd:'+slug]['summary'])
  self.assertIn('Armor Class: 13 + Dexterity modifier (Dexterity modifier maximum 2)',text('hide-armor-plus-1'))
 def test_prior_data_unchanged(self):
  ledger=json.loads((ROOT/'catalog/crafting/plus-one-2026-11-19.json').read_text())
  for collection,old in ledger['baseline'].items():
   current={x['id']:x for x in self.p[collection]}
   for id,expected in old.items():self.assertEqual(hashlib.sha256(json.dumps(current[id],sort_keys=True,ensure_ascii=False).encode()).hexdigest(),expected,id)
 def test_prices_and_shield_tool_are_explicit(self):
  self.assertEqual(self.items['srd:longsword-plus-1']['source_value_cp'],41500)
  self.assertEqual(self.items['srd:plate-armor-plus-1']['source_value_cp'],550000)
  self.assertEqual(self.items['srd:shield-plus-1']['source_value_cp'],41000)
  r=next(r for r in self.p['recipes'] if r['id']=='recipe:enchant-shield');self.assertIn('DM-approved shield crafting tool',r['requirements']);self.assertIn('DM approval',r['changes'])
  for slug in ['pistol','musket']:
   r=next(r for r in self.p['recipes'] if r['id']=='recipe:enchant-'+slug)
   self.assertEqual(r['requirements'],['Arcana','DM-approved firearm enchanting tool'])
   self.assertIn('requires DM approval',r['changes'])
   self.assertNotIn('Smith’s Tools',self.processes[r['process_id']]['steps'][0]['text'])
if __name__=='__main__':unittest.main()
