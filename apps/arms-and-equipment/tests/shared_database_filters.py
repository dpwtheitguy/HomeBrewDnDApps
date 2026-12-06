#!/usr/bin/env python3
"""Broad filter composition against a Python oracle from shared semantic tables.
Runs only on disposable emulator-5584. Catalog capture separately checks every
item. Expected predicates are independent of the app's SQL query construction.
"""
import argparse,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'scripts'))
from shared_content_tools import open_database
s=importlib.util.spec_from_file_location('q',ROOT/'apps/crafttable/tests/v2_android_acceptance.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apk',type=Path,default=ROOT/'outputs/arms-and-equipment-guide-debug.apk');p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
with open_database(args.apk)as(db,manifest):
 rows={r['id']:dict(r)for r in db.execute('SELECT id,name,name_key,type,ruleset,source_id,rarity FROM items')};values={r['item_id']:dict(r)for r in db.execute('SELECT * FROM content_item_values')}
 for r in rows.values():r.update(tags=set(),associations=set(),profiles=set(),value=values[r['id']]['effective_value_cp'],rarity_key='varies'if values[r['id']]['rarity_mode']=='varies'else(r['rarity']or'').lower().replace(' ','-'))
 for id,tag in db.execute('SELECT item_id,tag FROM effective_tags'):rows[id]['tags'].add(tag)
 for id,entity in db.execute('SELECT item_id,entity_id FROM associations'):rows[id]['associations'].add(entity)
 for profile,id in db.execute('SELECT profile,item_id FROM item_proficiencies'):rows[id]['profiles'].add(profile)
 for r in rows.values():r['initial']=next((ch for ch in q.qa.unicodedata.normalize('NFKD',r['name']).casefold() if ch.isalnum()),'');r['initial']=r['initial']if r['initial']in'abcdefghijklmnopqrstuvwxyz'else'#'
TYPES=q.qa.TYPES

def matches(row,case):
 category=case.get('category','All');f=case.get('facets',{})
 if category in TYPES and row['type']not in TYPES[category]:return False
 if category=='Magic'and'magic'not in row['tags']:return False
 for key,column in [('source','source_id'),('ruleset','ruleset'),('rarity','rarity_key')]:
  if f.get(key)and row[column]!=f[key]:return False
 for key in ['setting','region','culture']:
  if f.get(key)and f[key]not in row['associations']:return False
 if f.get('proficiency')and f['proficiency']not in row['profiles']:return False
 for key,prefix in [('enchantment',''),('property','property:'),('damage','damage:')]:
  if f.get(key)and prefix+f[key]not in row['tags']:return False
 if case.get('initial')and row['initial']!=case['initial']:return False
 if 'min'in case or'max'in case:
  if row['value']is None:return False
  if row['value']<round(float(case.get('min',0))*100)or row['value']>round(float(case.get('max',1e15))*100):return False
 if case.get('term')and f.get('scope')=='exact'and row['name'].lower()!=case['term'].lower():return False
 return True
cases=[]
def add(name,**opts):cases.append((name,opts))
categories=['All',*TYPES,'Magic'];sources=sorted({r['source_id']for r in rows.values()})
for cat in categories:
 add('Category '+cat,category=cat)
 for source in sources:add(cat+' / '+source,category=cat,facets={'source':source})
for letter in 'abcdefghijklmnopqrstuvwxyz#':add('Initial '+letter,initial=letter)
for low,high in [(0,0),(0,1),(0,5),(1,5),(2,2),(5,25),(10,10),(25,100),(50,50),(100,1000),(200,200),(1000,20000),(20000,100000)]:
 for cat in categories:add(f'{cat} guide budget{low}–{high}gp',category=cat,min=str(low),max=str(high))
for profile in ['rogue-2024','fighter-2024']:
 for cat in categories:add(profile+' / '+cat,category=cat,facets={'proficiency':profile})
for cat in categories:add('Mystara / '+cat,category=cat,facets={'setting':'setting:mystara'})
for rare in ['common','uncommon','rare','very-rare','legendary','artifact','varies']:
 add('Magic rarity '+rare,category='Magic',facets={'rarity':rare})
for id in ['open5e-srd-2024:srd-2024_dagger','open5e-srd-2024:srd-2024_potion-of-giant-strength','bg3-wiki:12161']:
 row=rows[id];add('Exact '+row['name'],term=row['name'],facets={'scope':'exact'})
 for maximum in ['1','2','10','50','200']:
  add(row['name']+' / cap'+maximum,term=row['name'],facets={'scope':'exact'},max=maximum)
for sort in ['price-asc','price-desc','alpha','reverse']:add('Sort '+sort,sort=sort)
checks=[]
try:
 q.launch('org.completeguide.armory');dev=q.attach('org.completeguide.armory','https://armory.local/');dev.eval('if(!document.getElementById("workshop-bag").hidden)closeInspection();true');dev.eval(q.qa.SETUP)
 for name,case in cases:
  # UI sort selector uses relevance, name, reverse and price variants.
  dev.eval('armoryQA.run('+json.dumps(case)+')');result=dev.result();expected={id for id,row in rows.items()if matches(row,case)};actual={r['id']for r in result['items']}
  ok=result['total']==len(expected)and actual<=expected and len(actual)==min(48,len(expected));checks.append({'name':name,'options':case,'expected_count':len(expected),'actual_count':result['total'],'passed':ok,'unexpected_ids':sorted(actual-expected)})
  assert ok,checks[-1]
  if case.get('sort'):
   selected=[rows[id] for id in expected]
   sort=case['sort']
   if sort in ['price-asc','price-desc']:
    descending=sort=='price-desc';concrete=[r for r in selected if r['value']is not None];unknown=[r for r in selected if r['value']is None]
    ordered=sorted(concrete,key=lambda r:(r['value'],r['name_key'],r['id']),reverse=descending)+sorted(unknown,key=lambda r:(r['name_key'],r['id']),reverse=descending)
   else:ordered=sorted(selected,key=lambda r:(r['name_key'],r['id']),reverse=sort=='reverse')
   assert [r['id']for r in result['items']]==[r['id']for r in ordered[:48]],name+' ordering differs from semantic oracle'
 for name,case in [('Dagger exact guide2gp',{'term':rows['open5e-srd-2024:srd-2024_dagger']['name'],'facets':{'scope':'exact','source':'open5e-srd-2024'},'min':'2','max':'2'}),('Giant family no scalar budget',{'term':rows['open5e-srd-2024:srd-2024_potion-of-giant-strength']['name'],'facets':{'scope':'exact','source':'open5e-srd-2024'},'max':'1000000000'})]:
  dev.eval('armoryQA.run('+json.dumps(case)+')');result=dev.result();assert result['total']==(1 if name.startswith('Dagger') else 0);checks.append({'name':name,'passed':True})
 dev.eval('armoryQA.run({facets:{setting:"setting:mystara",proficiency:"rogue-2024"}})');dev.result()
 dev.eval('armoryQA.result=null;Array.from(byId("active-filters").querySelectorAll("button")).find(b=>b.textContent.includes("Rogue")).click();true');result=dev.result()
 assert dev.eval('facets.proficiency.value')=='' and dev.eval('facets.setting.value')=='setting:mystara'
 expected={id for id,row in rows.items() if matches(row,{'facets':{'setting':'setting:mystara'}})}
 assert result['total']==len(expected)
 checks.append({'name':'Remove Rogue chip retains only Mystara filter and removes stale selection','passed':True})
 (args.output/'results.json').write_text(json.dumps({'passed':len(checks),'failed':0,'catalog_ids':len(rows),'shared_database_sha256':manifest['database_sha256'],'checks':checks},indent=2)+'\n');print('PASS '+str(len(checks))+' actual Android filter/sort/budget compositions against3352-ID semantic oracle.')
finally:
 try:dev.eval('armoryQA.restore();true')
 except Exception:pass
 for sock in q.sockets:
  try:sock.close()
  except Exception:pass
 for port in q.ports:q.subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],capture_output=True)
