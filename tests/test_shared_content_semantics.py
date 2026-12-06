"""Independent D&D semantic checks for the shared content projections.

Source fidelity and normalization are separate: preserved source rows may differ
from a reviewed effective overlay. Mutation cases change only disposable DBs.
"""
from pathlib import Path
from zipfile import ZipFile
import hashlib,importlib.util,json,shutil,sqlite3,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('semantic_content_builder',ROOT/'scripts/build_shared_content.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
FAMILY='open5e-srd-2024:srd-2024_potion-of-giant-strength'
class SharedContentSemantics(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.folder=Path(cls.temp.name);cls.archive=ROOT/'builds/shared-item-catalog-latest.zip';cls.output=cls.folder/'good';cls.manifest=builder.build(cls.archive,cls.output);cls.good=cls.output/'kahns-content.db'
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def mutate(self,action):
  path=self.folder/'mutated.db';shutil.copy2(self.good,path)
  with sqlite3.connect(path)as db:action(db)
  return path
 def rejected(self,action,pattern='differs|mismatch|invalid|integer|empty'):
  with self.assertRaisesRegex(ValueError,pattern):builder.validate_database(self.mutate(action))
 def rewrite_document(self,db,path,change):
  value=json.loads(db.execute('SELECT payload FROM content_documents WHERE path=?',(path,)).fetchone()[0]);change(value);payload=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'));db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(payload,hashlib.sha256(payload.encode()).hexdigest(),path))
 def test_current_pack_reference_counts_and_preserved_source_rows(self):
  self.assertEqual(builder.validate_database(self.good)['items'],3352)
  with sqlite3.connect(self.good)as db,ZipFile(self.archive)as archive:
   source_manifest=json.loads(archive.read('manifest.json'));source_path=archive.extract(source_manifest['database'],self.folder/'source')
   with sqlite3.connect(source_path)as source:self.assertEqual(dict(db.execute('SELECT id,data_json FROM items')),dict(source.execute('SELECT id,data_json FROM items')))
   for name in archive.namelist():
    if name.startswith('catalog/supplements/')and name.endswith('.json'):
     self.assertEqual(db.execute('SELECT payload FROM content_documents WHERE path=?',('web/'+Path(name).name,)).fetchone()[0].encode(),archive.read(name))
  self.assertEqual({key:self.manifest['counts'][key]for key in ['crafting_items','mappings','recipes','processes','shops','offline_cards']},{'crafting_items':156,'mappings':144,'recipes':135,'processes':135,'shops':11,'offline_cards':149})
 def test_six_source_verified_variants_without_implicit_inventory_mapping(self):
  expected={'hill':(21,'uncommon',20000),'frost':(23,'rare',200000),'stone':(23,'rare',200000),'fire':(25,'rare',200000),'cloud':(27,'very-rare',2000000),'storm':(29,'legendary',10000000)}
  with sqlite3.connect(self.good)as db:
   variants=db.execute('SELECT id,profile_json,rarity,value_cp,ruleset FROM item_variants WHERE parent_item_id=?',(FAMILY,)).fetchall();self.assertEqual(len(variants),6)
   for id,profile,rarity,price,ruleset in variants:
    self.assertEqual((json.loads(profile)['score'],rarity,price),expected[id.split(':variant:')[-1]]);self.assertEqual(ruleset,'dnd-2024');self.assertEqual(json.loads(profile)['duration'],{'value':1,'unit':'hour'})
    self.assertIsNone(db.execute('SELECT catalog_item_id FROM content_item_mappings WHERE catalog_item_id=?',(id,)).fetchone())
   self.assertEqual(db.execute('SELECT quote_status,effective_value_cp,min_value_cp,max_value_cp,magic_status,rarity_mode FROM content_item_values WHERE item_id=?',(FAMILY,)).fetchone(),('requires_variant',None,20000,10000000,'magical','varies'))
   self.assertEqual(db.execute('SELECT price_copper,buy_copper FROM item_cards WHERE id=?',(FAMILY,)).fetchone(),(None,None))
   raw=json.loads(db.execute('SELECT data_json FROM items WHERE id=?',(FAMILY,)).fetchone()[0]);self.assertFalse(raw['magic']);self.assertIsNone(raw['rarity']);self.assertIn('mundane',raw['tags'])
   tags={r[0]for r in db.execute('SELECT tag FROM effective_tags WHERE item_id=?',(FAMILY,))};self.assertIn('magic',tags);self.assertNotIn('mundane',tags)
 def test_all_price_indices_match_effective_universal_quote_not_legacy_buy_multiplier(self):
  with sqlite3.connect(self.good)as db:
   rows=db.execute('SELECT c.id,c.price_copper,c.buy_copper,v.effective_value_cp FROM item_cards c JOIN content_item_values v ON v.item_id=c.id').fetchall();self.assertEqual(len(rows),3352)
   for id,listed,buy,effective in rows:self.assertEqual((listed,buy),(effective,effective),id)
   # Concrete positive control:2gpRogue'sMorsel had a5gpneutral-buy metadata figure.
   id=db.execute("SELECT catalog_item_id FROM content_item_mappings WHERE crafting_item_id='bg3:rogues'").fetchone()[0]
   self.assertEqual(db.execute('SELECT buy_copper FROM item_cards WHERE id=?',(id,)).fetchone()[0],200)
   raw=json.loads(db.execute('SELECT source_price_json FROM content_item_values WHERE item_id=?',(id,)).fetchone()[0]);self.assertEqual(raw['base_cost_gp'],'2');self.assertNotEqual(raw['base_buy_gp'],'2')
 def test_source_declared_variable_rarity_remains_varies_without_new_variants_or_quotes(self):
  expected_modes={FAMILY:('varies','requires_variant'),'open5e-srd-2024:srd-2024_ioun-stone':('varies','reference_value'),'open5e-srd-2024:srd-2024_potions-of-healing':('varies','reference_value')}
  with sqlite3.connect(self.good)as db:
   for id,expected in expected_modes.items():
    self.assertEqual(db.execute('SELECT rarity_mode,quote_status FROM content_item_values WHERE item_id=?',(id,)).fetchone(),expected)
    self.assertEqual(db.execute('SELECT rarity,rarity_key FROM item_cards WHERE id=?',(id,)).fetchone(),('Varies','varies'))
   self.assertEqual(db.execute('SELECT COUNT(*)FROM item_variants').fetchone()[0],6)
  for raw in ['varies','Varies',' VARIES ','vArIeS']:self.assertEqual(builder.source_rarity_mode(raw),'varies')
  for raw in ['rare','Uncommon','legendary']:self.assertEqual(builder.source_rarity_mode(raw),'single')
  for raw in [None,'']:self.assertEqual(builder.source_rarity_mode(raw),'unspecified')
  self.rejected(lambda db:db.execute("UPDATE content_item_values SET rarity_mode='single' WHERE item_id='open5e-srd-2024:srd-2024_ioun-stone'"))
 def test_variant_ruleset_mutation_cannot_cross_parent_edition(self):
  self.rejected(lambda db:db.execute("UPDATE item_variants SET ruleset='bg3' WHERE id=?",(FAMILY+':variant:hill',)))
 def test_canonical_and_sql_variant_cannot_both_change_to_other_parent_ruleset(self):
  def change(db):
   db.execute("UPDATE item_variants SET ruleset='bg3' WHERE id=?",(FAMILY+':variant:hill',))
   self.rewrite_document(db,'web/item-variants.json',lambda doc:doc['families'][FAMILY]['variants'][0].update(ruleset='bg3'))
  self.rejected(change)
 def test_variant_profile_and_price_must_match_source_backed_registry(self):
  self.rejected(lambda db:db.execute("UPDATE item_variants SET value_cp=1 WHERE id=?",(FAMILY+':variant:hill',)))
  self.rejected(lambda db:db.execute("UPDATE item_variants SET profile_json='{}' WHERE id=?",(FAMILY+':variant:hill',)))
 def test_family_cannot_reacquire_scalar_fallback_quote(self):
  self.rejected(lambda db:db.execute("UPDATE content_item_values SET quote_status='reference_value',effective_value_cp=5000,min_value_cp=5000,max_value_cp=5000 WHERE item_id=?",(FAMILY,)))
 def test_family_document_range_must_match_concrete_variants(self):
  self.rejected(lambda db:self.rewrite_document(db,'web/item-variants.json',lambda doc:doc['families'][FAMILY].update(guide_value_min_cp=5000)))
 def test_budget_index_cannot_keep_old_buy_multiplier(self):
  self.rejected(lambda db:db.execute("UPDATE item_cards SET buy_copper=buy_copper*2.5 WHERE id=(SELECT catalog_item_id FROM content_item_mappings WHERE crafting_item_id='bg3:rogues')"))
 def test_component_unit_and_quantity_match_declared_recipe(self):
  self.rejected(lambda db:db.execute("UPDATE content_recipe_components SET unit='50-ft length' WHERE recipe_id='recipe:brew-healing' AND ordinal=0 AND role='input'"))
  self.rejected(lambda db:db.execute("UPDATE content_recipe_components SET quantity=2 WHERE recipe_id='recipe:brew-healing' AND ordinal=0 AND role='input'"))
 def test_recipe_confirmation_and_prerequisite_projection_cannot_disappear(self):
  self.rejected(lambda db:db.execute('UPDATE content_recipes SET physical_materials_required=0 WHERE physical_materials_required=1'))
  self.rejected(lambda db:db.execute("UPDATE content_recipe_requirements SET requirement_text='No proficiency required' WHERE recipe_id='recipe:enchant-longsword' AND ordinal=0"))
 def test_offline_card_cannot_change_ruleset_even_with_valid_document_digest(self):
  def change(db):
   self.rewrite_document(db,'web/item-details.json',lambda doc:doc['items'][next(iter(doc['items']))].update(ruleset='other-ruleset'))
  self.rejected(change)
 def test_process_time_must_match_canonical_agreement_definition(self):
  self.rejected(lambda db:db.execute("UPDATE content_processes SET duration_hours=0 WHERE id='process:enchant-longsword'"))
 def test_both_aliases_cannot_desynchronize_from_normalized_crafting_values(self):
  def change(db):
   for name in ['web/crafting.json','web/crafting-recipes.json']:
    self.rewrite_document(db,name,lambda doc:doc['items'][0].update(price_cp=doc['items'][0]['price_cp']+1))
  self.rejected(change)
 def test_raw_price_metadata_cannot_change_behind_effective_quote(self):
  def change(db):
   id=db.execute("SELECT catalog_item_id FROM content_item_mappings WHERE crafting_item_id='bg3:rogues'").fetchone()[0];price=json.loads(db.execute('SELECT price_json FROM item_prices WHERE item_id=?',(id,)).fetchone()[0]);price['base_cost_gp']='1';db.execute('UPDATE item_prices SET price_json=? WHERE item_id=?',(json.dumps(price),id))
  self.rejected(change)
 def test_shop_location_cannot_drift_behind_matching_definition_json(self):
  def change(db):
   row=db.execute('SELECT id,region_id FROM content_merchants WHERE region_id IS NOT NULL LIMIT1'.replace('LIMIT1','LIMIT 1')).fetchone();different=db.execute("SELECT id FROM content_locations WHERE kind='region' AND id!=?LIMIT1".replace('LIMIT1',' LIMIT 1'),(row[1],)).fetchone();db.execute('UPDATE content_merchants SET region_id=? WHERE id=?',(different[0],row[0]))
  self.rejected(change)
 def test_known_world_closure_has_concrete_registry_label_and_preserved_original(self):
  with sqlite3.connect(self.good)as db,ZipFile(self.archive)as archive:
   self.assertEqual(db.execute("SELECT payload FROM content_documents WHERE path='source-taxonomy.json'").fetchone()[0].encode(),archive.read('catalog/taxonomy/entities.json'))
   row=db.execute("SELECT kind,label,definition_json FROM content_entities WHERE id='region:known-world'").fetchone();self.assertEqual(row[:2],('region','Known World'));self.assertEqual(json.loads(row[2])['parent_ids'],['setting:mystara'])
   self.assertEqual(db.execute('SELECT COUNT(*)FROM content_entity_references WHERE definition_available=0').fetchone()[0],0)
  self.rejected(lambda db:db.execute("UPDATE content_entities SET label='Unverified invented region' WHERE id='region:known-world'"))
 def test_exact_copper_authoring_rejects_boolean_values(self):
  with sqlite3.connect(self.good)as db:
   pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0]);records={id:json.loads(data)for id,data in db.execute('SELECT id,data_json FROM items')};icons={Path(p).stem for p, in db.execute('SELECT path FROM content_assets')}
  pack['items'][0]['source_value_cp']=True
  with self.assertRaises(ValueError):builder.validate_pack(pack,records,icons)
if __name__=='__main__':unittest.main()
