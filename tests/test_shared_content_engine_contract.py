"""Coherent shared DBs must still satisfy the crafting runtime contract."""
import hashlib,importlib.util,json,shutil,sqlite3,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('engine_contract_content_builder',ROOT/'scripts/build_shared_content.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
CASES=('fractional-process','empty-recipe-output','empty-modification-rules')
def coherent_mutation(path,case):
 """Keep SQL, both runtime aliases and their digests consistent deliberately."""
 with sqlite3.connect(path)as db:
  pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0])
  if case=='fractional-process':
   recipe=next(r for r in pack['recipes']if r['id']=='recipe:make-dagger');process=next(p for p in pack['processes']if p['id']==recipe['process_id']);process['duration_hours']=1.5
   db.execute('UPDATE content_processes SET duration_hours=?,definition_json=? WHERE id=?',(1.5,builder.encoded(process),process['id']))
  elif case=='empty-recipe-output':
   recipe=next(r for r in pack['recipes']if r['id']=='recipe:make-dagger');recipe['outputs']=[]
   db.execute('UPDATE content_recipes SET definition_json=? WHERE id=?',(builder.encoded(recipe),recipe['id']));db.execute("DELETE FROM content_recipe_components WHERE recipe_id=? AND role='output'",(recipe['id'],))
  elif case=='empty-modification-rules':
   mod=pack['modifications'][0];mod['rules']=[];db.execute('UPDATE content_modifications SET definition_json=? WHERE id=?',(builder.encoded(mod),mod['id']))
  else:raise ValueError('Unknown mutation: '+case)
  text=builder.encoded(pack)
  for name in ['web/crafting.json','web/crafting-recipes.json']:db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,hashlib.sha256(text.encode()).hexdigest(),name))
 return pack
class SharedContentEngineContract(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name);cls.manifest=builder.build(ROOT/'builds/shared-item-catalog-latest.zip',cls.root/'good');cls.good=cls.root/'good/kahns-content.db'
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def rejected(self,case,pattern):
  path=self.root/(case+'.db');shutil.copy2(self.good,path);coherent_mutation(path,case)
  with self.assertRaisesRegex(ValueError,pattern):builder.validate_database(path)
 def test_valid_pack_still_passes(self):self.assertEqual(builder.validate_database(self.good)['recipes'],135)
 def test_fractional_work_time_rejects_before_project_can_claim_ready(self):self.rejected('fractional-process','invalid work hours')
 def test_empty_outputs_reject_before_craft_or_card_render(self):self.rejected('empty-recipe-output','outputs')
 def test_empty_modification_rules_reject_before_engine_initialization(self):self.rejected('empty-modification-rules','rules')
if __name__=='__main__':unittest.main()
