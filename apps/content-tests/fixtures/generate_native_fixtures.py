#!/usr/bin/env python3
"""Generate the three authored coherent-but-invalid crafting engine fixtures.

Only disposable copies are modified. This port deliberately preserves the
original fractional-process, empty-output and empty-modification-rules cases.
"""
import argparse,hashlib,json,sqlite3,sys,tempfile
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts'))
from shared_content_tools import database_bytes
CASES=('fractional-process','empty-recipe-output','empty-modification-rules')
def encoded(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def coherent_mutation(path,case):
 with sqlite3.connect(path)as db:
  pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0])
  if case=='fractional-process':
   recipe=next(r for r in pack['recipes']if r['id']=='recipe:make-dagger');process=next(p for p in pack['processes']if p['id']==recipe['process_id']);process['duration_hours']=1.5
   db.execute('UPDATE content_processes SET duration_hours=?,definition_json=? WHERE id=?',(1.5,encoded(process),process['id']))
  elif case=='empty-recipe-output':
   recipe=next(r for r in pack['recipes']if r['id']=='recipe:make-dagger');recipe['outputs']=[]
   db.execute('UPDATE content_recipes SET definition_json=? WHERE id=?',(encoded(recipe),recipe['id']));db.execute("DELETE FROM content_recipe_components WHERE recipe_id=? AND role='output'",(recipe['id'],))
  elif case=='empty-modification-rules':
   mod=pack['modifications'][0];mod['rules']=[];db.execute('UPDATE content_modifications SET definition_json=? WHERE id=?',(encoded(mod),mod['id']))
  else:raise ValueError('Unknown mutation: '+case)
  text=encoded(pack)
  for name in ['web/crafting.json','web/crafting-recipes.json']:db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,hashlib.sha256(text.encode()).hexdigest(),name))
 return pack

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apk',type=Path,default=ROOT/'builds/kahns-crafttable-latest-debug.apk');parser.add_argument('--output',type=Path,default=ROOT/'outputs/content-tests/authoring');args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
 payload,original=database_bytes(args.apk);result=[]
 for case in CASES:
  with tempfile.TemporaryDirectory(prefix='content-engine-fixture-')as temp:
   path=Path(temp)/'candidate.db';path.write_bytes(payload);coherent_mutation(path,case);data=path.read_bytes();manifest=json.loads(json.dumps(original));manifest['bytes']=len(data);manifest['database_sha256']=hashlib.sha256(data).hexdigest()
   with sqlite3.connect(path)as db:manifest['documents']=dict(db.execute('SELECT path,sha256 FROM content_documents'))
   archive=out/('native-'+case+'.zip')
   with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=1)as z:z.writestr('kahns-content.db',data);z.writestr('content-manifest.json',encoded(manifest))
   result.append({'case':case,'archive':str(archive),'base_apk_sha256':hashlib.sha256(args.apk.read_bytes()).hexdigest(),'base_database_sha256':original['database_sha256'],'candidate_database_sha256':manifest['database_sha256']})
 (out/'native-fixture-index.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
