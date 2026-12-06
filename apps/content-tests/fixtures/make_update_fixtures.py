#!/usr/bin/env python3
"""Generate explicit disposable shared-content import fixtures, never live saves.
All modified archives are QA fixtures, not source-approved content releases.
"""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import argparse,copy,hashlib,json,sqlite3,tempfile,warnings
from decimal import Decimal
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/content-tests/fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def fixture_archive(name,dbbytes,manifest,entries=None):
 path=OUT/(name+'.zip');payloads=entries if entries is not None else [('content-manifest.json',(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()),('kahns-content.db',dbbytes)]
 with warnings.catch_warnings(),ZipFile(path,'w',ZIP_DEFLATED,compresslevel=1)as z:
  warnings.simplefilter('ignore',UserWarning)
  for member,payload in payloads:
   info=ZipInfo(member,(1980,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;z.writestr(info,payload,compress_type=ZIP_DEFLATED,compresslevel=1)
 return path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=ROOT/'builds/kahns-content-latest.zip');p.add_argument('--output',type=Path,default=OUT);a=p.parse_args();globals()['OUT']=a.output.resolve();OUT.mkdir(parents=True,exist_ok=True)
 with ZipFile(a.base)as z:original=json.loads(z.read('content-manifest.json'));baseline=z.read('kahns-content.db')
 assert sha(baseline)==original['database_sha256']and len(baseline)==original['bytes']
 records=[]
 def add(name,dbbytes=baseline,manifest=None,entries=None,expected='reject',reason=''):
  m=copy.deepcopy(original)if manifest is None else manifest;f=fixture_archive(name,dbbytes,m,entries);records.append({'name':name,'file':f.name,'sha256':sha(f.read_bytes()),'expected':expected,'reason':reason,'manifest_database_sha256':m.get('database_sha256'),'baseline_database_sha256':original['database_sha256']})
 for name,key,value in [('schema2','schema_version',2),('engine2','engine_contract',2),('schema-fractional','schema_version',1.5),('schema-string','schema_version','1'),('empty-version','content_version',''),('checksum-wrong','database_sha256','0'*64),('size-wrong','bytes',len(baseline)-1)]:
  m=copy.deepcopy(original);m[key]=value;add(name,manifest=m,reason='Strict manifest/size/hash guard')
 add('database-truncated',dbbytes=baseline[:-4096],reason='Declared content byte length/hash differs')
 pair=[('content-manifest.json',enc(original).encode()),('kahns-content.db',baseline)]
 add('path-traversal',entries=pair+[('../private-player-save.xml',b'QA; must never be written')],reason='Unexpected/traversal archive member')
 add('duplicate-db',entries=pair+[('kahns-content.db',baseline)],reason='Duplicate database entry')
 add('missing-manifest',entries=[('kahns-content.db',baseline)],reason='Incomplete archive')
 m=copy.deepcopy(original);m['documents']['web/item-details.json']='0'*64;add('outer-document-index-wrong',manifest=m,reason='Outer document index must match actual verified records')
 m=copy.deepcopy(original);m['counts']['items']=1;add('outer-counts-wrong',manifest=m,reason='Declared item count must match actual database')
 def mutate(name,action,expected='reject',reason=''):
  with tempfile.TemporaryDirectory(prefix='kahns-admin-fixture-')as td:
   file=Path(td)/'kahns-content.db';file.write_bytes(baseline)
   with sqlite3.connect(file)as db:
    db.execute('PRAGMA foreign_keys=OFF');action(db)
    m=copy.deepcopy(original);inputs=copy.deepcopy(m['inputs']);inputs['admin_qa_fixture']=name
    for key,path in [('crafting_sha256','web/crafting.json'),('merchants_sha256','web/merchants.json'),('clarifications_sha256','web/item-clarifications.json'),('variants_sha256','web/item-variants.json')]:
     payload=db.execute('SELECT payload FROM content_documents WHERE path=?',(path,)).fetchone()[0];inputs[key]=sha(payload.encode())
    crafted=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0]);header=enc({'content_version':crafted['content_version'],'sha256':inputs['crafting_sha256']});db.execute("UPDATE content_documents SET payload=?,sha256=? WHERE path='web/content-manifest.json'",(header,sha(header.encode())))
    fingerprint=sha(enc(inputs).encode());version='1.'+fingerprint[:24];m['inputs']=inputs;m['content_version']=version
    for key,value in [('inputs',inputs),('content_version',version),('input_fingerprint',fingerprint)]:db.execute('UPDATE content_metadata SET value=? WHERE key=?',(enc(value),key))
    m['documents']={path:digest for path,digest in db.execute('SELECT path,sha256 FROM content_documents')}
    for key,table in [('documents','content_documents'),('items','items'),('crafting_items','content_crafting_items'),('mappings','content_item_mappings'),('recipes','content_recipes'),('processes','content_processes'),('shops','content_shops'),('merchants','content_merchants'),('variants','item_variants')]:
     try:m['counts'][key]=db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]
     except sqlite3.OperationalError:pass # Deliberately missing-table fixture retains its impossible original declaration.
    m['counts']['unresolved_entity_refs']=db.execute('SELECT COUNT(*) FROM content_entity_references WHERE definition_available=0').fetchone()[0]
   payload=file.read_bytes();m['database_sha256']=sha(payload);m['bytes']=len(payload);add(name,payload,m,expected=expected,reason=reason)
 def document_edit(db,action):
  pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0]);action(pack);text=enc(pack)
  for path in ['web/crafting.json','web/crafting-recipes.json']:db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,sha(text.encode()),path))
 mutate('runtime-unit-drift',lambda db:document_edit(db,lambda p:next(i for i in p['items']if i['id']=='srd:rope').update(unit='100-ft length')),reason='Runtime document unit differs from normalized/old identity contract')
 mutate('runtime-ruleset-drift',lambda db:document_edit(db,lambda p:p['items'][0].update(ruleset='dnd-2024')),reason='Runtime item ruleset differs from normalized mapping')
 mutate('runtime-mapping-drift',lambda db:document_edit(db,lambda p:p['items'][0].update(catalog_item_id='bg3-wiki:10185')),reason='Runtime mapping differs from normalized mapping')
 mutate('runtime-component-drift',lambda db:document_edit(db,lambda p:p['recipes'][0]['inputs'][0].update(quantity=99)),reason='Runtime recipe inputs differ from normalized component/definition rows')
 mutate('normalized-unit-drift',lambda db:db.execute("UPDATE content_crafting_items SET unit='100-ft length' WHERE id='srd:rope'"),reason='Normalized unit disagrees with source definition/runtime and old contract')
 mutate('normalized-ruleset-drift',lambda db:db.execute("UPDATE items SET ruleset='bg3' WHERE id='open5e-srd-2024:srd-2024_rope'"),reason='Canonical ruleset changed without coherent projection/old contract')
 mutate('identity-removal',lambda db:db.execute("DELETE FROM content_shops WHERE id=(SELECT id FROM content_shops ORDER BY id LIMIT1)".replace('LIMIT1','LIMIT 1')),reason='Existing shop ID removal must fail projection/compatibility checks')
 mutate('nonrequired-document-digest',lambda db:db.execute("UPDATE content_documents SET payload='{}' WHERE path='web/curated-item-details.json'"),reason='Every document digest must validate before activation, not only required core paths')
 mutate('missing-required-table',lambda db:db.execute('DROP TABLE content_item_values'),reason='Required semantic projection table missing')
 mutate('normalized-requirement-removal',lambda db:db.execute("DELETE FROM content_recipe_requirements WHERE recipe_id='recipe:enchant-longsword' AND ordinal=1"),reason='Typed proficiency/tool requirement removed while runtime recipe retains it')
 mutate('normalized-component-unit-drift',lambda db:db.execute("UPDATE content_recipe_components SET unit='50-ft length' WHERE recipe_id='recipe:brew-healing' AND role='input' AND ordinal=0"),reason='Component unit disagrees with its crafting item or wildcard family')
 mutate('metadata-engine-drift',lambda db:db.execute("UPDATE content_metadata SET value='2' WHERE key='engine_contract'"),reason='Internal metadata engine differs from outer manifest')
 mutate('undeclared-unresolved-reference',lambda db:db.execute("INSERT INTO content_entity_references VALUES('test:undefined-entity',0)"),reason='Actual unresolved reference count differs from declared zero')
 def merchant_drift(db):
  path='web/merchants.json';value=json.loads(db.execute('SELECT payload FROM content_documents WHERE path=?',(path,)).fetchone()[0]);value['merchants'][0]['name']='QA runtime-only merchant rename';text=enc(value);db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,sha(text.encode()),path))
 mutate('runtime-merchant-drift',merchant_drift,reason='Runtime merchant directory differs from normalized merchant definitions')
 mutate('variant-ruleset-drift',lambda db:db.execute("UPDATE item_variants SET ruleset='bg3' WHERE id=(SELECT id FROM item_variants ORDER BY id LIMIT 1)"),reason='Variant ruleset differs from its authored overlay and parent')
 def profile_drift(db):
  id,text=db.execute('SELECT id,profile_json FROM item_variants ORDER BY id LIMIT 1').fetchone();value=json.loads(text);value['score']=99;db.execute('UPDATE item_variants SET profile_json=? WHERE id=?',(enc(value),id))
 mutate('variant-profile-drift',profile_drift,reason='Typed combat profile differs from exact authored variant definition')
 mutate('variant-value-drift',lambda db:db.execute('UPDATE item_variants SET value_cp=value_cp+1 WHERE id=(SELECT id FROM item_variants ORDER BY id LIMIT 1)'),reason='Typed variant guide value differs from its source-backed authored definition')
 mutate('variant-parent-drift',lambda db:db.execute("UPDATE item_variants SET parent_item_id='open5e-srd-2024:srd-2024_ioun-stone' WHERE id=(SELECT id FROM item_variants ORDER BY id LIMIT 1)"),reason='Variant points to a different existing canonical parent than its authored family')
 mutate('family-classification-drift',lambda db:db.execute("UPDATE content_item_values SET magic_status='mundane',rarity_mode='single' WHERE item_id='open5e-srd-2024:srd-2024_potion-of-giant-strength'"),reason='Variable magical family would regress to mundane/single classification')
 def scalar_drift(db):
  id='open5e-srd-2024:srd-2024_potion-of-giant-strength';db.execute("UPDATE content_item_values SET quote_status='reference_value',effective_value_cp=5000,min_value_cp=5000,max_value_cp=5000 WHERE item_id=?",(id,));db.execute('UPDATE item_cards SET price_copper=5000,buy_copper=5000 WHERE id=?',(id,))
 mutate('family-scalar-quote-drift',scalar_drift,reason='Variant family illegally reintroduces scalar50gp price and budget index')
 def coherent_unit_change(db):
  pack=json.loads(db.execute("SELECT payload FROM content_documents WHERE path='web/crafting.json'").fetchone()[0]);rope=next(i for i in pack['items']if i['id']=='srd:rope');rope['unit']='each';text=enc(pack)
  for path in ['web/crafting.json','web/crafting-recipes.json']:db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,sha(text.encode()),path))
  db.execute("UPDATE content_crafting_items SET unit='each',definition_json=? WHERE id='srd:rope'",(enc(rope),));db.execute("UPDATE content_item_mappings SET unit='each' WHERE crafting_item_id='srd:rope'");db.execute("UPDATE content_item_values SET unit='each' WHERE item_id='open5e-srd-2024:srd-2024_rope'");db.execute("UPDATE content_recipe_components SET unit='each' WHERE crafting_item_id='srd:rope'")
 mutate('coherent-existing-unit-change',coherent_unit_change,reason='Internally coherent candidate must still reject changing old Rope quantity-unit contract')
 for label,table,key in [('price','item_prices','item_id'),('card','item_cards','id'),('search','item_search','id')]:
  mutate('prepared-'+label+'-missing',lambda db,t=table,k=key:db.execute('DELETE FROM '+t+' WHERE '+k+'=?',('bg3-wiki:10185',)),reason='Prepared '+table+' projection is missing one unmapped canonical ID while items count remains3352')
  def orphan(db,t=table,k=key):
   columns=[r[1]for r in db.execute('PRAGMA table_info('+t+')')];fields=','.join(columns);select=','.join('? 'if field==k else field for field in columns);db.execute('INSERT INTO '+t+'('+fields+') SELECT '+select+' FROM '+t+' LIMIT 1',('qa:orphan-prepared-id',))
  mutate('prepared-'+label+'-orphan',orphan,reason='Prepared '+table+' projection has an orphan ID not present in canonical items')
  def duplicate(db,t=table,k=key):
   columns=[r[1]for r in db.execute('PRAGMA table_info('+t+')')];fields=','.join(columns)
   if t!='item_search':
    db.execute('CREATE TABLE admin_duplicate_copy AS SELECT *FROM '+t);db.execute('DROP TABLE '+t);db.execute('ALTER TABLE admin_duplicate_copy RENAME TO '+t)
   db.execute('INSERT INTO '+t+'('+fields+') SELECT '+fields+' FROM '+t+' WHERE '+k+'=? LIMIT 1',('bg3-wiki:10185',))
  mutate('prepared-'+label+'-duplicate',duplicate,reason='Prepared '+table+' projection has duplicate stable ID rows; no scalar-count-only acceptance')
 def additive(db):
  text=enc({'type':'admin-qa-content-update','note':'Disposable additive document; no gameplay rules or player saves changed.'});db.execute('INSERT INTO content_documents VALUES(?,?,?)',('web/qa-update-info.json',text,sha(text.encode())))
 mutate('valid-additive-document',additive,expected='accept',reason='New passive document; all existing IDs/rulesets/units preserved; rollback-compatible')
 def correction(db):
  document='web/item-prices.json';prices=json.loads(db.execute('SELECT payload FROM content_documents WHERE path=?',(document,)).fetchone()[0])
  eligible=[id for (id,)in db.execute("SELECT v.item_id FROM content_item_values v JOIN items i ON i.id=v.item_id LEFT JOIN content_item_mappings m ON m.catalog_item_id=v.item_id WHERE m.catalog_item_id IS NULL AND v.quote_status='reference_value' AND i.rarity IS NOT NULL AND i.rarity!='varies' ORDER BY v.item_id")if prices['records'][id].get('method')in ['magic-rarity','existing-estimate']]
  assert eligible;id=eligible[0];price=prices['records'][id];new_value=Decimal(price['base_cost_gp'])+1
  price.update(base_cost_gp=format(new_value,'f'),base_buy_gp=format(new_value*Decimal('2.5'),'f'),base_sell_gp=format(new_value*Decimal('.4'),'f'),method='existing-estimate',basis='ADMIN QA hypothetical appraisal update; NOT production source correction')
  text=enc(prices);db.execute('UPDATE content_documents SET payload=?,sha256=? WHERE path=?',(text,sha(text.encode()),document))
  row=json.loads(db.execute('SELECT price_json FROM item_prices WHERE item_id=?',(id,)).fetchone()[0]);row.update(price);row['method_label']='ADMIN QA explicit guide appraisal';db.execute('UPDATE item_prices SET price_json=? WHERE item_id=?',(enc(row),id))
  amount=int(new_value*100);db.execute("UPDATE content_item_values SET effective_value_cp=?,min_value_cp=?,max_value_cp=?,source_price_json=?,basis='ADMIN QA hypothetical guide override; NOT production source correction' WHERE item_id=?",(amount,amount,amount,enc(price),id))
  db.execute('UPDATE item_cards SET price_copper=?,buy_copper=? WHERE id=?',(amount,amount,id))
 mutate('valid-unmapped-price-override',correction,expected='accept',reason='QA-only coherent authored appraisal update on one unmapped, single-rarity item; same IDs/rulesets/units; original item rules unchanged')
 (OUT/'fixture-index.json').write_text(json.dumps({'fixture_only':True,'baseline_pack_sha256':sha(a.base.read_bytes()),'baseline_database_sha256':sha(baseline),'baseline_manifest':original,'records':records},indent=2)+'\n');print(json.dumps({'fixtures':len(records),'accept':sum(r['expected']=='accept'for r in records),'reject':sum(r['expected']=='reject'for r in records),'index':str(OUT/'fixture-index.json')},indent=2))
if __name__=='__main__':main()
