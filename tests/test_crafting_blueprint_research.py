"""Research prototype controls; these are not Android crafting acceptance."""
import importlib.util,json,unittest
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('prototype',ROOT/'scripts/crafting_blueprint_prototype.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
class BlueprintResearch(unittest.TestCase):
 def setUp(self):self.example=p.excalibur_club()
 def compose(self,base=None,mods=None,decor=None,approval=True):
  e=self.example;return p.compose(base or e['chassis'],e['inspiration'],mods if mods is not None else e['power_packages'],decor if decor is not None else e['cosmetics'],'rare',approval)
 def test_worked_example_has_reconciled_cost_time_and_prerequisites(self):
  e=self.example;self.assertEqual(e['total_cost_cp'],232505);self.assertEqual(e['solo_hours'],424);self.assertEqual(e['weight_lb_estimate'],2.1);self.assertEqual(e['requirements']['skill_proficiencies'],['Arcana']);self.assertEqual(e['requirements']['spells_prepared_on_each_enchanting_day'],['Fireball']);self.assertEqual(e['requirements']['enchanting_workdays'],50);self.assertNotIn('Arcana',e['requirements']['tool_proficiencies_and_access'])
 def test_colors_do_not_change_gameplay(self):
  c=deepcopy(self.example['cosmetics']);c[0]['name']='Purple-and-silver finish';new=self.compose(decor=c)
  self.assertEqual(new['chassis'],self.example['chassis']);self.assertEqual(new['power_packages'],self.example['power_packages']);self.assertEqual(new['total_cost_cp'],self.example['total_cost_cp'])
 def test_diamonds_change_accounting_without_spell_damage(self):
  c=deepcopy(self.example['cosmetics']);c.append({'name':'One additional ornamental diamond','cost_cp':10000,'hours':8,'weight_delta_lb':0.02,'required_tools':['Jeweler’s Tools'],'gameplay_changes':False});new=self.compose(decor=c)
  self.assertEqual(new['total_cost_cp']-self.example['total_cost_cp'],10000);self.assertEqual(new['solo_hours']-self.example['solo_hours'],8);self.assertEqual(new['power_packages'],self.example['power_packages'])
 def test_inspiration_is_not_an_implicit_power_grant(self):
  with self.assertRaises(ValueError):self.compose(mods=[])
  self.assertEqual(self.example['chassis']['damage'],'1d4 Bludgeoning + Strength modifier');self.assertNotIn('Versatile',self.example['chassis']['properties'])
 def test_false_or_string_approval_and_negative_costs_cannot_pass(self):
  for a in [False,'false',0,1,None]:
   with self.subTest(approval=a),self.assertRaises(ValueError):self.compose(approval=a)
  for field,value in [('raw_material_cp',-1),('raw_material_cp',True),('craft_hours',-8),('craft_hours',0),('weight_lb',float('nan'))]:
   base=deepcopy(self.example['chassis']);base[field]=value
   with self.subTest(field=field,value=value),self.assertRaises(ValueError):self.compose(base=base)
 def test_duplicate_and_renamed_identical_power_is_rejected(self):
  mods=deepcopy(self.example['power_packages'])*2
  with self.assertRaises(ValueError):self.compose(mods=mods)
  mods=[deepcopy(self.example['power_packages'][0]) for _ in range(2)];mods[1]['id']='renamed-copy';mods[1]['name']='Another label'
  with self.assertRaisesRegex(ValueError,'Renamed identical'):self.compose(mods=mods)
 def test_incomplete_spell_rules_or_source_flags_reject(self):
  for field,value in [('complete_rules','false'),('source_urls',[]),('source_urls',['javascript:bad']),('requires_spell_review',True),('uses_caster_spell_slots',None),('requires_casting_components',None),('charges',True),('requires_prepared_spells_each_crafting_day',[''])]:
   mods=deepcopy(self.example['power_packages']);mods[0][field]=value
   with self.subTest(field=field),self.assertRaises(ValueError):self.compose(mods=mods)
 def test_annotations_cannot_disguise_duplicate_powers(self):
  for field,value in [('flavor','Different engravings'),('review_note','Reviewed twice'),('spell_source','https://example.org/source')]:
   mods=[deepcopy(self.example['power_packages'][0]) for _ in range(2)];mods[1]['id']='renamed';mods[1][field]=value
   with self.subTest(field=field),self.assertRaisesRegex(ValueError,'Renamed identical'):self.compose(mods=mods)
  # A lone annotation stays available for legitimate creative documentation.
  mods=deepcopy(self.example['power_packages']);mods[0]['flavor']='Blue sparks';result=self.compose(mods=mods)
  self.assertEqual(result['power_packages'][0]['flavor'],'Blue sparks')
 def test_cosmetics_cannot_hide_mechanical_changes(self):
  c=deepcopy(self.example['cosmetics']);c[0]['gameplay_changes']=True
  with self.assertRaises(ValueError):self.compose(decor=c)
 def test_cycle_disconnected_and_empty_construction_graphs_fail(self):
  for nodes in [[],[{'id':'a','requires':['b']},{'id':'b','requires':['a']}],[{'id':'a','requires':[]},{'id':'b','requires':[]}],[{'id':'a','requires':['missing']}]]:
   with self.subTest(nodes=nodes),self.assertRaises(ValueError):p.graph_check(nodes)
 def test_scrolls_and_artifacts_have_no_fake_generic_price(self):
  with self.assertRaises(ValueError):p.rarity_budget('artifact')
  with self.assertRaises(ValueError):p.rarity_budget('rare',spell_scroll=True)
  self.assertEqual(p.rarity_budget('rare',consumable=True)['magic_material_cp'],100000)
  with self.assertRaises(ValueError):p.rarity_budget('rare',consumable='false')
 def test_corpus_is_exact_and_does_not_claim_playable_approval(self):
  data=json.loads((ROOT/'research/crafting-design-2026-11-26/magic-item-corpus-1000.json').read_text())['items'];self.assertEqual(len(data),1000);self.assertEqual(len({r['family_key'] for r in data}),1000)
  for r in data:self.assertTrue(r['source_urls']);self.assertFalse(r['playable_recipe_approved']);self.assertFalse(r['original_artifact_required']);self.assertTrue(any(n.get('blocking_review_required') for n in r['construction_route']));p.graph_check(r['construction_route'])
if __name__=='__main__':unittest.main()
