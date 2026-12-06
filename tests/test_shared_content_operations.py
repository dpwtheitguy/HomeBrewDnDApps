"""Independent DBA mutation checks for actual built shared-content snapshots.

These are isolated database checks, not Android installer/migration evidence.
The root's instrumentation tests separately exercise Java atomic activation.
"""
from copy import deepcopy
import hashlib,importlib.util,json,sqlite3,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('admin_content_builder',ROOT/'scripts/build_shared_content.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
def encoded(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def digest(value):return hashlib.sha256(value).hexdigest()
class SharedContentOperations(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
  with ZipFile(ROOT/'outputs/shared-content/kahns-content.zip')as archive:
   cls.manifest=json.loads(archive.read('content-manifest.json'));cls.payload=archive.read('kahns-content.db')
  if digest(cls.payload)!=cls.manifest['database_sha256']:raise AssertionError('Build a consistent shared content pack before running operations checks')
  with ZipFile(ROOT/'builds/shared-item-catalog-latest.zip')as original:
   release=json.loads(original.read('manifest.json'));source=cls.root/'source.db';source.write_bytes(original.read(release['database']))
  with sqlite3.connect(source)as db:cls.source_ids={r[0]for r in db.execute('SELECT id FROM items')}
  cls.base=cls.root/'baseline.db';cls.base.write_bytes(cls.payload)
  with sqlite3.connect(cls.base)as db:
   pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0]);cls.expected_mappings=sum(bool(i['catalog_item_id'])for i in pack['items'])
   cls.expected_families=len(json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/item-variants.json'").fetchone()[0])['families'])
  builder.validate_database(cls.base) # A broken baseline must never make negative mutations look like valid rejection tests.
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def mutate(self,name,action):
  path=self.root/(name+'.db');path.write_bytes(self.payload)
  with sqlite3.connect(path)as db:action(db)
  return path
 def edit_runtime(self,db,action):
  pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0]);action(pack);text=encoded(pack)
  for path in ['web/crafting.json','web/crafting-recipes.json']:db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,digest(text.encode()),path))
 def test_baseline_snapshot_and_document_index_are_independently_exact(self):
  self.assertEqual(len(self.payload),self.manifest['bytes']);self.assertEqual(builder.validate_database(self.base)['items'],len(self.source_ids))
  with sqlite3.connect(self.base)as db:
   actual={path:digest(payload.encode())for path,payload in db.execute('SELECT path,payload FROM content_documents')}
   stored=dict(db.execute('SELECT path,sha256 FROM content_documents'));self.assertEqual(actual,stored);self.assertEqual(actual,self.manifest['documents'])
   metadata={key:json.loads(value)for key,value in db.execute('SELECT key,value FROM content_metadata')}
   self.assertEqual(metadata['content_version'],self.manifest['content_version']);self.assertEqual(metadata['schema_version'],self.manifest['schema_version']);self.assertEqual(metadata['engine_contract'],self.manifest['engine_contract']);self.assertEqual(metadata['inputs'],self.manifest['inputs'])
 def test_runtime_only_unit_ruleset_mapping_and_component_changes_reject(self):
  edits=[lambda p:next(i for i in p['items']if i['id']=='srd:rope').update(unit='each'),lambda p:p['items'][0].update(ruleset='dnd-2024'),lambda p:p['items'][0].update(catalog_item_id='bg3-wiki:10185'),lambda p:p['recipes'][0]['inputs'][0].update(quantity=99)]
  for index,edit in enumerate(edits):
   path=self.mutate('runtime-'+str(index),lambda db:self.edit_runtime(db,edit))
   # The full authoring gate now catches cross-edition ingredients before
   # normalized projection comparison; both paths must reject the candidate.
   pattern='cross-mode or unresolved inputs'if index==1 else'Crafting item definitions|Recipe definitions'
   with self.subTest(index=index),self.assertRaisesRegex(ValueError,pattern):builder.validate_database(path)
 def test_normalized_prerequisite_and_component_unit_changes_reject(self):
  statements=["DELETE FROM content_recipe_requirements WHERE recipe_id='recipe:enchant-longsword' AND ordinal=1","UPDATE content_recipe_components SET unit='50-ft length' WHERE recipe_id='recipe:brew-healing' AND role='input' AND ordinal=0"]
  for index,sql in enumerate(statements):
   path=self.mutate('typed-'+str(index),lambda db:db.execute(sql))
   with self.subTest(index=index),self.assertRaisesRegex(ValueError,'Recipe prerequisite projection|Recipe component projection'):builder.validate_database(path)
 def test_runtime_only_merchant_directory_change_rejects(self):
  def edit(db):
   path='web/merchants.json';value=json.loads(db.execute('SELECT payload FROM content_documents WHERE path=?',(path,)).fetchone()[0]);value['merchants'][0]['name']='QA unmatched merchant rename';text=encoded(value);db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,digest(text.encode()),path))
  with self.assertRaisesRegex(ValueError,'Merchant definitions'):builder.validate_database(self.mutate('merchant',edit))
 def test_immutable_core_rows_and_private_state_exclusion(self):
  with sqlite3.connect(self.base)as db:
   self.assertEqual({r[0]for r in db.execute('SELECT id FROM items')},self.source_ids)
   tables={r[0]for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   self.assertFalse({'inventory','workshop','user_notes','custom_magic_items','equipment_instances','equipment_projects','transfer_receipts'}&tables)
   self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok');self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
   self.assertEqual(db.execute('SELECT COUNT(*)FROM content_item_mappings').fetchone()[0],self.expected_mappings)
   self.assertEqual(db.execute("SELECT COUNT(*)FROM content_item_values WHERE quote_status='requires_variant'").fetchone()[0],self.expected_families)
if __name__=='__main__':unittest.main()
