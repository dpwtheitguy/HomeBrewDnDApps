"""Ported authored Builder_Custom armor-role mutations; generated files are QA-only."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import argparse,json,sqlite3,hashlib,copy,tempfile
R=Path(__file__).resolve().parents[3];parser=argparse.ArgumentParser(description='Generate the two coherent owned-armor compatibility fixtures.');parser.add_argument('--apk',type=Path,default=R/'builds/kahns-crafttable-latest-debug.apk');parser.add_argument('--output',type=Path,default=R/'outputs/content-tests/armor');args=parser.parse_args();OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=True);enc=lambda v:json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'));sha=lambda b:hashlib.sha256(b).hexdigest()
with ZipFile(args.apk)as apk:
 import io
 with ZipFile(io.BytesIO(apk.read('assets/shared-content.zip')))as z:baseline=z.read('kahns-content.db');m0=json.loads(z.read('content-manifest.json'))
records=[]
for field,newvalue in [('kind','gear'),('category','shield')]:
 name='owned-armor-'+field+'-change'
 with tempfile.TemporaryDirectory()as td:
  file=Path(td)/'kahns-content.db';file.write_bytes(baseline)
  with sqlite3.connect(file)as db:
   p=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0]);item=next(i for i in p['items']if i['id']=='kahns:samurai-armor');item['equipment_profile'][field]=newvalue;mod=p['modifications'][0];mod['compatible_item_ids'].remove('kahns:samurai-armor')
   for doc in ['web/crafting.json','web/crafting-recipes.json']:
    text=enc(p);db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,sha(text.encode()),doc))
   db.execute('UPDATE content_crafting_items SET definition_json=? WHERE id=?',(enc(item),item['id']));db.execute('UPDATE content_modifications SET definition_json=? WHERE id=?',(enc(mod),mod['id']))
   m=copy.deepcopy(m0);inputs=copy.deepcopy(m['inputs']);inputs['builder_custom_qa_fixture']=name;inputs['crafting_sha256']=sha(enc(p).encode());text=enc({'content_version':p['content_version'],'sha256':inputs['crafting_sha256']});db.execute("UPDATE content_documents SET payload=?,sha256=? WHERE path='web/content-manifest.json'",(text,sha(text.encode())))
   fp=sha(enc(inputs).encode());version='1.'+fp[:24];m['inputs']=inputs;m['content_version']=version
   for key,value in [('inputs',inputs),('content_version',version),('input_fingerprint',fp)]:db.execute('UPDATE content_metadata SET value=? WHERE key=?',(enc(value),key))
   m['documents']={path:digest for path,digest in db.execute('SELECT path,sha256 FROM content_documents')}
  data=file.read_bytes();m['database_sha256']=sha(data);m['bytes']=len(data)
  target=OUT/(name+'.zip')
  with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=1)as z:z.writestr('content-manifest.json',json.dumps(m,indent=2,sort_keys=True)+'\n');z.writestr('kahns-content.db',data)
  records.append({'file':str(target),'fixture':name,'baseline_database_sha256':m0['database_sha256'],'candidate_database_sha256':m['database_sha256'],'expected':'reject before library activation to protect existing owned armor instances','mutations':[f'kahns:samurai-armor equipment_profile.{field} -> {newvalue}','remove same ID from armor-spikes compatible_item_ids, keep fresh candidate engine valid'],'sha256':sha(target.read_bytes())})
(OUT/'profile-fixtures.json').write_text(json.dumps(records,indent=2));print(json.dumps(records,indent=2))
