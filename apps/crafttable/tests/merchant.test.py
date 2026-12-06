#!/usr/bin/env python3
"""Shared location identity and append-only onboarding compatibility fixtures."""
from copy import deepcopy
import importlib.util,json
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[3]
def module(name,file):
 s=importlib.util.spec_from_file_location(name,ROOT/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
v=module('merchant_validation','scripts/validate_merchants.py')
a=module('batch_import','scripts/onboard_crafttable_bg3_batch.py')
class MerchantTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.directory=json.loads((ROOT/'catalog/merchants/directory.json').read_text());cls.pack=json.loads((ROOT/'catalog/crafting/crafting.json').read_text());cls.keys=v.armory_shop_keys()
 def validate(self,d):return v.validate_data(d,self.pack['shops'],self.keys)
 def test_both_app_mappings_and_nullable_regional_locations(self):
  self.validate(self.directory)
  field=next(m for m in self.directory['merchants']if m.get('crafttable_shop_id')=='shop:field')
  self.assertIsNone(field['settlement_id']);self.assertEqual(field['region_id'],'region:chult')
  standard=next(m for m in self.directory['merchants']if m.get('armory_shop_key')=='standard')
  self.assertEqual(standard['name'],'City Outfitter');self.assertIsNotNone(standard.get('crafttable_shop_id'))
 def test_unknown_region_rejects(self):
  d=deepcopy(self.directory);d['merchants'][0]['region_id']='region:missing'
  with self.assertRaises(ValueError):self.validate(d)
 def test_wrong_setting_parent_rejects(self):
  d=deepcopy(self.directory);d['merchants'][0]['setting_id']='setting:mystara'
  with self.assertRaises(ValueError):self.validate(d)
 def test_town_in_another_region_rejects(self):
  d=deepcopy(self.directory);d['merchants'][0]['settlement_id']=d['settlements'][0]['id']
  with self.assertRaises(ValueError):self.validate(d)
 def test_duplicate_crafttable_mapping_rejects(self):
  d=deepcopy(self.directory);d['merchants'][1]['crafttable_shop_id']=d['merchants'][0]['crafttable_shop_id']
  with self.assertRaises(ValueError):self.validate(d)
 def test_missing_armory_mapping_rejects(self):
  d=deepcopy(self.directory);m=next(x for x in d['merchants']if x.get('armory_shop_key')=='standard');del m['armory_shop_key']
  with self.assertRaises(ValueError):self.validate(d)
 def test_published_merchant_requires_source(self):
  d=deepcopy(self.directory);m=next(x for x in d['merchants']if x['provenance_kind']=='published-setting-merchant');m.pop('source_url',None)
  with self.assertRaises(ValueError):self.validate(d)
 def test_wrong_business_name_cannot_claim_same_identity(self):
  d=deepcopy(self.directory);d['merchants'][0]['name']='A Different Business'
  with self.assertRaises(ValueError):self.validate(d)
 def test_reapplying_batch_cannot_regress_later_content_version(self):
  pack=deepcopy(self.pack);pack['content_version']='2026-11-18.9';ledger=json.loads((ROOT/'catalog/crafting/bg3-expansion-2026-11-18.json').read_text())
  merged=a.apply_batch(pack,ledger);self.assertEqual(merged['content_version'],'2026-11-18.9');self.assertEqual(merged['shops'],pack['shops']);self.assertEqual(merged['recipes'],pack['recipes'])
if __name__=='__main__':unittest.main()
