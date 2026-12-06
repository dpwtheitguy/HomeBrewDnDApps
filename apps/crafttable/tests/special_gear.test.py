#!/usr/bin/env python3
"""Independent expected mechanics and source boundary checks for special gear."""
import hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('d',ROOT/'scripts/build_crafting_details.py');d=importlib.util.module_from_spec(s);s.loader.exec_module(d)
class SpecialGear(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=json.loads((ROOT/'catalog/crafting/crafting.json').read_text());cls.i={x['id']:x for x in cls.p['items']};cls.r={x['id']:x for x in cls.p['recipes']};cls.proc={x['id']:x for x in cls.p['processes']};cls.l=json.loads((ROOT/'catalog/crafting/batches/special-gear-2026-11-19.json').read_text())
  with tempfile.TemporaryDirectory() as td:cls.cards=d.build(ROOT/'builds/shared-item-catalog-latest.zip',cls.p,Path(td)/'cards.json')['items']
 def test_exact_requested_scope_and_preserved_baseline(self):
  self.assertEqual(set(self.l['inline_card_ids']),{'kahns:'+s for s in ['eyepatch','katana','samurai-armor','boomerang','crossbow-grappling-launcher']})
  for col,old in self.l['baseline'].items():
   cur={x['id']:x for x in self.p[col]}
   self.assertEqual(set(cur),set(old)|set(self.l['new_ids'][col]))
   for id,sha in old.items():self.assertEqual(hashlib.sha256(json.dumps(cur[id],sort_keys=True,ensure_ascii=False).encode()).hexdigest(),sha,id)
 def test_every_new_design_has_full_local_card_and_explicit_provenance(self):
  for id in self.l['inline_card_ids']:
   i=self.i[id];self.assertIsNone(i['catalog_item_id']);self.assertIsNone(i['source_value_cp']);self.assertEqual(i['price_basis'],'campaign-estimated-appraisal');self.assertIn(id,self.cards);self.assertGreater(len(self.cards[id]['sections']),3);self.assertIn('provenance',self.cards[id]);self.assertIn('equipment_profile',i)
 def test_katana_is_longword_not_bg3_magic_or_finesse(self):
  i=self.i['kahns:katana'];p=i['equipment_profile'];self.assertEqual((p['damage_dice'],p['damage_type'],p['ability'],p['mastery']),('1d8','slashing','Strength','Sap'));self.assertEqual(p['properties'],{'Versatile':'1d10'});self.assertEqual(i['offline_card']['provenance']['base_catalog_id'],'open5e-srd-2024:srd-2024_longsword');self.assertEqual(i['price_cp'],1500);self.assertFalse(p['magical'])
 def test_samurai_armor_is_complete_scale_mail_reskin(self):
  p=self.i['kahns:samurai-armor']['equipment_profile'];self.assertEqual((p['ac_base'],p['dexterity_cap'],p['category'],p['weight_lb']),(14,2,'medium',45));self.assertTrue(p['stealth_disadvantage']);self.assertEqual((p['don_minutes'],p['doff_minutes']),(5,1));self.assertIsNone(p['strength_requirement'])
 def test_boomerang_never_borrows_magic_bonus_or_return(self):
  p=self.i['kahns:boomerang']['equipment_profile'];self.assertEqual((p['damage_dice'],p['damage_type'],p['ability'],p['normal_range_ft'],p['long_range_ft']),('1d4','bludgeoning','Dexterity',60,120));self.assertFalse(p['automatic_return']);self.assertFalse(p['magical']);self.assertIsNone(p['mastery'])
 def test_eyepatch_and_rope_zero_cost_still_require_physical_parts(self):
  for slug in ['eyepatch','rope']:
   r=self.r['recipe:make-'+slug];self.assertEqual(r['inputs'],[]);self.assertTrue(r['physical_materials_required']);self.assertEqual(self.proc[r['process_id']]['duration_hours'],8)
  p=self.i['kahns:eyepatch']['equipment_profile'];self.assertEqual(p['ac_bonus'],0);self.assertFalse(p['magical']);self.assertFalse(p['attunement'])
 def test_launcher_requires_real_distinct_parts_and_limits(self):
  r=self.r['recipe:make-crossbow-grappling-launcher'];self.assertEqual(r['inputs'],[{'item_id':'srd:light-crossbow','quantity':1},{'item_id':'srd:grappling-hook','quantity':1},{'item_id':'srd:rope','quantity':1},{'item_id':'supplies:tinker','quantity':10}]);self.assertEqual(r['requirements'],['Tinker’s Tools']);self.assertTrue(r['physical_materials_required']);self.assertEqual(self.proc[r['process_id']]['duration_hours'],64)
  p=self.i['kahns:crossbow-grappling-launcher']['equipment_profile'];self.assertEqual(p['range_ft'],50);self.assertEqual(p['check'],{'ability':'Dexterity','skill':'Acrobatics','dc':13});self.assertEqual(p['load_actions'],1);self.assertEqual(p['launch_actions'],1);self.assertIsNone(p['combat_damage'])
 def test_rope_length_is_not_misattributed_to_2024(self):
  self.assertIn('campaign supply-unit convention',self.i['srd:rope']['unit_note'])
  self.assertIn('does not specify length',self.r['recipe:make-rope']['changes'])
  card=self.cards['open5e-srd-2024:srd-2024_rope'];self.assertIn('Crafttable supply unit',[s['title'] for s in card['sections']])
 def test_actual_icon_authors_are_credited(self):
  from zipfile import ZipFile
  with ZipFile(ROOT/'builds/shared-item-catalog-latest.zip') as archive:manifest=json.loads(archive.read('catalog/images/manifest.json'))
  credits=(ROOT/'apps/crafttable/web/crafttable.js').read_text().lower().replace(' ','').replace('-','')
  for author in {manifest['icons'][i['icon']]['author'] for i in self.p['items']}:self.assertIn(author.replace('-',''),credits)
 def test_new_shop_is_explicit_original_campaign_stock(self):
  s=next(x for x in self.p['shops'] if x['id']=='shop:wayfarers-workshop');self.assertIn('special-gear',s['tags']);self.assertIn('Original campaign',s['description']);self.assertEqual(s['core_quantity'],12)
if __name__=='__main__':unittest.main()
