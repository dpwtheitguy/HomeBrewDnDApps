#!/usr/bin/env python3
"""Armor-spike definition coverage, restrictions and typed onboarding checks."""
import importlib.util,json,sqlite3,tempfile,unittest
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('v',ROOT/'scripts/validate_crafting.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
class ArmorContent(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=json.loads((ROOT/'catalog/crafting/crafting.json').read_text());cls.mod=cls.p['modifications'][0]
  with ZipFile(ROOT/'builds/shared-item-catalog-latest.zip') as z,tempfile.TemporaryDirectory() as td:
   manifest=json.loads(z.read('manifest.json'));cls.icons={Path(n).stem for n in z.namelist() if n.startswith('catalog/images/types/') and n.endswith('.svg')}
   with sqlite3.connect(z.extract(manifest['database'],td)) as db:cls.catalog={x['id']:x for raw, in db.execute('select data_json from items') for x in [json.loads(raw)]}
 def validate(self,p):return v.validate_data(p,set(self.catalog),self.icons)
 def test_compatible_roster_is_every_tabletop_suit_not_shields_or_bg3(self):
  expected=[]
  for i in self.p['items']:
   armor=self.catalog.get(i['catalog_item_id'],{}).get('mechanics',{}).get('armor')
   if i['ruleset']=='dnd-2024' and ((armor and armor['name']!='Shield') or i.get('equipment_profile',{}).get('kind')=='armor'):expected.append(i['id'])
  self.assertEqual(sorted(expected),self.mod['compatible_item_ids']);self.assertEqual(len(expected),25)
  for bad in ['srd:shield','srd:shield-plus-1','kahns:eyepatch','srd:longsword']:self.assertNotIn(bad,expected)
 def test_costs_hours_weight_and_source_are_explicit(self):
  m=self.mod;self.assertEqual(m['inputs'],[{'item_id':'supplies:smith','quantity':25}]);self.assertEqual(m['requirements'],['Smith’s Tools']);self.assertEqual((m['duration_hours'],m['weight_delta_lb'],m['price_delta_cp']),(16,3,5000));self.assertIn('Homebrew',m['changes']);self.assertGreaterEqual(len(m['source_urls']),2)
 def test_combat_rules_preserve_all_approved_limits(self):
  t='\n'.join(x['text'] for x in self.mod['rules'])
  for phrase in ['training with that armor','Simple Melee weapon','reach 5 ft','1d4 Piercing damage + your Strength modifier','Once on each of your turns','not already Grappled by you','This rider deals 1d4 only','cannot critically hit','free hand','8 + your Strength modifier','one size larger','does not improve spike attack','no extra attack or Bonus Action','do not count as a weapon held in a hand']:self.assertIn(phrase,t)
 def test_invalid_installation_contracts_are_rejected(self):
  for field,value in [('version',True),('duration_hours',0),('weight_delta_lb',-1),('weight_delta_lb',float('nan')),('price_delta_cp',-1),('compatible_item_ids',['missing-armor']),('inputs',[{'item_id':'supplies:smith','quantity':0}]),('inputs',[]),('rules',[]),('rules',[{'title':'Rule','text':' '}]),('steps',[{'order':2,'text':'Step'}]),('source_urls',['javascript:bad'])]:
   p=deepcopy(self.p);p['modifications'][0][field]=value
   with self.subTest(field=field,value=value),self.assertRaises(ValueError):self.validate(p)
 def test_existing_batch_items_recipes_and_shops_unchanged(self):
  ledger=json.loads((ROOT/'catalog/crafting/batches/special-gear-2026-11-19.json').read_text())
  self.assertEqual({k:len(self.p[k]) for k in ['items','recipes','processes','shops']},ledger['expected_counts'])
if __name__=='__main__':unittest.main()
