"""Behavioral contracts for the one shared, read-only content artifact."""
from copy import deepcopy
import hashlib,importlib.util,json,shutil,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(ROOT/'scripts'))
from shared_content_tools import read_document
spec=importlib.util.spec_from_file_location('content_builder',ROOT/'scripts/build_shared_content.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class SharedContentBuilder(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.path=Path(cls.temp.name);cls.archive=ROOT/'builds/shared-item-catalog-latest.zip';cls.first=cls.path/'first';cls.manifest=b.build(cls.archive,cls.first)
  with sqlite3.connect(cls.first/'kahns-content.db')as db:
   cls.records={id:json.loads(data)for id,data in db.execute('SELECT id,data_json FROM items')};cls.pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0])
  with ZipFile(cls.archive)as archive:cls.icons={Path(n).stem for n in archive.namelist()if n.startswith('catalog/images/types/')}
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def db(self):return sqlite3.connect(self.first/'kahns-content.db')
 def test_rebuild_is_byte_identical_including_installable_zip(self):
  other=self.path/'second';again=b.build(self.archive,other)
  self.assertEqual(self.manifest,again)
  for filename in ['kahns-content.db','content-manifest.json','kahns-content.zip']:self.assertEqual((self.first/filename).read_bytes(),(other/filename).read_bytes())
 def test_verified_cache_avoids_rebuilding_but_corruption_is_never_reused(self):
  # Verified cache reuse still runs authoring validation; it must not invoke
  # the expensive card/search rebuild modules.
  with patch.object(b,'load_module',wraps=b.load_module)as loaded:
   self.assertEqual(b.build(self.archive,self.first,if_current=True),self.manifest)
   self.assertTrue(loaded.call_args_list)
   self.assertTrue(all(call.args[0]=='shared_content_crafting_validator'for call in loaded.call_args_list))
  corrupt=self.path/'corrupt';shutil.copytree(self.first,corrupt);(corrupt/'kahns-content.db').write_bytes(b'not sqlite')
  repaired=b.build(self.archive,corrupt,if_current=True);self.assertEqual(repaired,self.manifest)
  self.assertEqual((corrupt/'kahns-content.db').read_bytes(),(self.first/'kahns-content.db').read_bytes())
 def test_documents_preserve_source_and_runtime_aliases(self):
  with self.db()as db,ZipFile(self.archive)as archive:
   docs=dict(db.execute('SELECT path,payload FROM content_documents'))
   self.assertEqual(docs['web/crafting.json'],docs['web/crafting-recipes.json'])
   self.assertEqual(docs['web/crafting.json'],(ROOT/'catalog/crafting/crafting.json').read_text())
   for name in archive.namelist():
    if name.startswith('catalog/supplements/')and name.endswith('.json'):self.assertEqual(docs['web/'+Path(name).name],archive.read(name).decode())
    if name.startswith('catalog/images/types/')and name.endswith('.svg'):self.assertEqual(docs['web/'+name.removeprefix('catalog/')],archive.read(name).decode())
   self.assertEqual(docs['source-taxonomy.json'],archive.read('catalog/taxonomy/entities.json').decode())
   effective=json.loads(docs['entities.json']);self.assertIn('region:known-world',{r['id']for r in effective['entities']})
   self.assertEqual(self.manifest['unresolved_entity_refs'],[])
 def test_native_compatibility_and_no_user_state(self):
  with self.db()as db:
   self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)
   self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok');self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
   tables={r[0]for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   self.assertTrue({'items','item_search','item_cards','item_prices','content_documents'}<=tables)
   self.assertFalse({'inventory','owned_instances','saved_projects','user_notes','transfer_receipts'}&tables)
   self.assertFalse(self.manifest['user_state_included'])
 def test_source_first_value_mapping_and_explicit_units(self):
  with self.db()as db:
   rows={r[0]:r[1:]for r in db.execute('SELECT id,effective_value_cp,unit,catalog_item_id FROM content_crafting_items')}
   for item in self.pack['items']:
    effective=item['source_value_cp']if item.get('source_value_cp')is not None else item['price_cp'];self.assertEqual(rows[item['id']],(effective,item['unit'],item['catalog_item_id']))
   self.assertEqual(rows['bg3:rogues'][0],200);self.assertEqual(rows['srd:rope'][1],'50-ft length')
   self.assertEqual(db.execute('SELECT COUNT(*)FROM content_item_mappings').fetchone()[0],144)
 def test_family_price_and_classification_do_not_rewrite_source(self):
  parent='open5e-srd-2024:srd-2024_potion-of-giant-strength'
  with self.db()as db:
   values=db.execute('SELECT quote_status,effective_value_cp,min_value_cp,max_value_cp,magic_status,rarity_mode FROM content_item_values WHERE item_id=?',(parent,)).fetchone();self.assertEqual(values,('requires_variant',None,20000,10000000,'magical','varies'))
   self.assertEqual(db.execute('SELECT price_copper,buy_copper FROM item_cards WHERE id=?',(parent,)).fetchone(),(None,None))
   tags={r[0]for r in db.execute('SELECT tag FROM effective_tags WHERE item_id=?',(parent,))};self.assertIn('magic',tags);self.assertNotIn('mundane',tags)
   self.assertIn(('mundane',),db.execute('SELECT tag FROM tags WHERE item_id=?',(parent,)).fetchall())
   self.assertEqual(db.execute('SELECT COUNT(*)FROM item_variants WHERE parent_item_id=?',(parent,)).fetchone()[0],6)
   self.assertIsNone(db.execute('SELECT1 FROM content_item_mappings WHERE catalog_item_id=?'.replace('SELECT1','SELECT 1'),(parent,)).fetchone())
 def test_approved_crafttable_cards_are_preserved_exactly(self):
  with self.db()as db:
   self.assertEqual(db.execute("SELECT payload FROM content_documents WHERE path='web/item-details.json'").fetchone()[0].encode(),read_document(ROOT/'builds/kahns-crafttable-latest-debug.apk','web/item-details.json'))
 def test_invalid_mapping_unit_and_component_mutations_reject(self):
  cases=[]
  duplicate=deepcopy(self.pack);duplicate['items'][1]['catalog_item_id']=duplicate['items'][0]['catalog_item_id'];cases.append(duplicate)
  missing=deepcopy(self.pack);missing['recipes'][0]['inputs'][0]['item_id']='test:missing';cases.append(missing)
  unit=deepcopy(self.pack);unit['items'][0]['unit']='meters';cases.append(unit)
  cross=deepcopy(self.pack);cross['items'][0]['ruleset']='dnd-2024';cases.append(cross)
  for i,pack in enumerate(cases):
   with self.subTest(i=i),self.assertRaises(ValueError):b.validate_pack(pack,self.records,self.icons)
 def test_foreign_key_and_document_digest_mutations_reject(self):
  corrupt=self.path/'mutated.db';shutil.copy2(self.first/'kahns-content.db',corrupt)
  with sqlite3.connect(corrupt)as db:db.execute("UPDATE content_documents SET payload='{}' WHERE path='web/crafting.json'")
  with self.assertRaisesRegex(ValueError,'digest'):b.validate_database(corrupt)
  shutil.copy2(self.first/'kahns-content.db',corrupt)
  with sqlite3.connect(corrupt)as db:db.execute("UPDATE content_item_mappings SET catalog_item_id='test:missing' WHERE crafting_item_id='bg3:rogues'")
  with self.assertRaisesRegex(ValueError,'foreign keys'):b.validate_database(corrupt)
if __name__=='__main__':unittest.main()
