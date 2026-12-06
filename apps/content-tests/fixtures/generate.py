#!/usr/bin/env python3
"""Generate the agreed 51 native input fixtures from a reviewed release pair.

Ports the authored 45 DBA, one typed-index, three Minmax and two Custom cases.
No ignored historical outputs are read. All candidate data is disposable QA.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import argparse,copy,hashlib,importlib.util,json,shutil,sqlite3,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[3];ADMIN=Path(__file__).resolve().parent;OUT=ROOT/'outputs/content-tests/fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def refreshed_manifest(db,original,label):
 manifest=copy.deepcopy(original);inputs=copy.deepcopy(manifest['inputs']);inputs['admin_expanded_qa_fixture']=label
 for key,path in [('crafting_sha256','web/crafting.json'),('merchants_sha256','web/merchants.json'),('clarifications_sha256','web/item-clarifications.json'),('variants_sha256','web/item-variants.json')]:
  payload=db.execute('SELECT payload FROM content_documents WHERE path=?',(path,)).fetchone()[0];inputs[key]=sha(payload.encode())
 pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0]);header=enc({'content_version':pack['content_version'],'sha256':inputs['crafting_sha256']});db.execute("UPDATE content_documents SET payload=?,sha256=? WHERE path='web/content-manifest.json'",(header,sha(header.encode())))
 fingerprint=sha(enc(inputs).encode());version='1.'+fingerprint[:24];manifest['inputs']=inputs;manifest['content_version']=version
 for key,value in [('inputs',inputs),('input_fingerprint',fingerprint),('content_version',version)]:db.execute('UPDATE content_metadata SET value=?WHERE key=?',(enc(value),key))
 manifest['documents']=dict(db.execute('SELECT path,sha256 FROM content_documents'))
 return manifest

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',type=Path,default=ROOT/'builds/kahns-content-latest.zip');parser.add_argument('--apk',type=Path,default=ROOT/'builds/kahns-crafttable-latest-debug.apk');parser.add_argument('--output',type=Path,default=OUT);args=parser.parse_args();globals()['OUT']=args.output.resolve();OUT.mkdir(parents=True,exist_ok=True)
 with ZipFile(args.base)as z:baseline=z.read('kahns-content.db');manifest=json.loads(z.read('content-manifest.json'))
 if sha(baseline)!=manifest['database_sha256']or len(baseline)!=manifest['bytes']:raise RuntimeError('Released base content checksum/size differs from manifest')
 sys.path.insert(0,str(ROOT/'scripts'));from shared_content_tools import database_bytes
 apk=args.apk;apk_payload,apk_manifest=database_bytes(apk)
 if baseline!=apk_payload or manifest!=apk_manifest:raise RuntimeError('Released content ZIP and Crafttable APK differ; use a matching reviewed release pair')
 released=OUT/'released-content';released.mkdir(exist_ok=True)
 with ZipFile(args.base)as source:(released/'content-manifest.json').write_bytes(source.read('content-manifest.json'))
 (released/'kahns-content.db').write_bytes(baseline);shutil.copyfile(args.base,released/'kahns-content.zip')
 subprocess.run([sys.executable,str(ADMIN/'make_update_fixtures.py'),'--base',str(args.base),'--output',str(OUT)],check=True)
 index=json.loads((OUT/'fixture-index.json').read_text())
 assert len(index['records'])==45 and index['baseline_database_sha256']==manifest['database_sha256']
 def append(name,file,m,reason,details=None):
  data=file.read_bytes();index['records'].append({'name':name,'file':file.name,'sha256':sha(data),'expected':'reject','reason':reason,'manifest_database_sha256':m['database_sha256'],'baseline_database_sha256':manifest['database_sha256'],'details':details or {}})
 with tempfile.TemporaryDirectory()as td:
  dbpath=Path(td)/'typed.db';dbpath.write_bytes(baseline)
  with sqlite3.connect(dbpath)as db:
   target=db.execute("SELECT item_id FROM content_item_values WHERE quote_status='reference_value'AND effective_value_cp=200 ORDER BY item_id LIMIT1".replace('LIMIT1','LIMIT 1')).fetchone()[0]
   db.execute("UPDATE item_cards SET price_copper='200gp',buy_copper='200gp'WHERE id=?",(target,));types=db.execute('SELECT typeof(price_copper),typeof(buy_copper)FROM item_cards WHERE id=?',(target,)).fetchone();assert types==('text','text')
   m=refreshed_manifest(db,manifest,'typed-prepared-price-index')
  payload=dbpath.read_bytes();m['database_sha256']=sha(payload);m['bytes']=len(payload);file=OUT/'native-text-price-index.zip'
  with ZipFile(file,'w',ZIP_DEFLATED,compresslevel=1)as z:z.writestr('kahns-content.db',payload);z.writestr('content-manifest.json',enc(m))
  append('typed-prepared-price-index',file,m,'Text200gp coerces to expected200 using getLong but must reject nonINTEGER price/budget fields.',{'affected_id':target,'sqlite_types':types})
 subprocess.run([sys.executable,str(ADMIN/'generate_native_fixtures.py'),'--apk',str(apk),'--output',str(OUT/'authoring')],check=True)
 subprocess.run([sys.executable,str(ADMIN/'make_profile_fixtures.py'),'--apk',str(apk),'--output',str(OUT/'armor')],check=True)
 groups=[('authoring','native-fixture-index.json','archive','case'),('armor','profile-fixtures.json','file','fixture')]
 for group,indexname,filekey,namekey in groups:
  for record in json.loads((OUT/group/indexname).read_text()):
   source=Path(record[filekey]);source=source if source.is_absolute()else ROOT/source
   with ZipFile(source)as z:data=z.read('kahns-content.db');m=json.loads(z.read('content-manifest.json'))
   assert record.get('base_database_sha256',record.get('baseline_database_sha256'))==manifest['database_sha256']
   with tempfile.TemporaryDirectory()as td:
    dbpath=Path(td)/'candidate.db';dbpath.write_bytes(data)
    with sqlite3.connect(dbpath)as db:m=refreshed_manifest(db,m,record[namekey])
    data=dbpath.read_bytes();m['database_sha256']=sha(data);m['bytes']=len(data)
    destination=OUT/source.name
    with ZipFile(destination,'w',ZIP_DEFLATED,compresslevel=1)as z:z.writestr('kahns-content.db',data);z.writestr('content-manifest.json',enc(m))
   reason='Internallycoherent invalid crafting authoring must reject before activation.'if group=='authoring'else'Fresh-engine-valid armor capability change must reject against prior derived isArmor contract to preserve owned suits.'
   append(record[namekey],destination,m,reason,{'original_generator':str(Path(group)/source.name),'generator_baseline_database_sha256':manifest['database_sha256'],'kind':group})
 assert len(index['records'])==51 and sum(r['expected']=='reject'for r in index['records'])==49 and sum(r['expected']=='accept'for r in index['records'])==2
 for record in index['records']:
  assert record['baseline_database_sha256']==manifest['database_sha256'];assert sha((OUT/record['file']).read_bytes())==record['sha256']
 index['input_artifacts']={'released_pack_sha256':sha(args.base.read_bytes()),'released_crafttable_apk_sha256':sha(apk.read_bytes())}
 index['expanded_scope']='Agreed51cases:45DBA +1typedprice +3Minmaxengine +2Customarmor; no other cases.'
 staged=OUT/'fixture-index.json.tmp';staged.write_text(json.dumps(index,indent=2)+'\n');staged.replace(OUT/'fixture-index.json')
 subprocess.run([sys.executable,str(ADMIN/'verify.py'),'--fixtures',str(OUT),'--base',str(args.base),'--apk',str(apk)],check=True)
 print(json.dumps({'ready':True,'records':51,'reject':49,'accept':2,'baseline_database_sha256':manifest['database_sha256'],'index':str(OUT/'fixture-index.json')},indent=2))
if __name__=='__main__':main()
