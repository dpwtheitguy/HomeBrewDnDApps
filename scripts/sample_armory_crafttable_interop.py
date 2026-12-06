#!/usr/bin/env python3
"""Choose a reproducible Armory sample, including every Crafttable mapping."""
import argparse,collections,hashlib,io,json,sqlite3,tempfile
from pathlib import Path
from zipfile import ZipFile
from shared_content_tools import open_database,read_document
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sample(armory,crafttable,count,seed):
 with open_database(armory)as(db,manifest):
  items=[dict(r)for r in db.execute('select * from items')];prices={r['item_id']:json.loads(r['price_json'])for r in db.execute('select * from item_prices')}
 pack=json.loads(read_document(crafttable,'web/crafting.json'))
 mapped={i['catalog_item_id']:i for i in pack['items']if i['catalog_item_id']};byid={r['id']:r for r in items}
 if not set(mapped)<=set(byid):raise ValueError('Crafttable mapping absent from Armory')
 if not len(mapped)<=count<=len(items):raise ValueError('Sample count must include every mapping and fit catalog')
 selected=set(mapped);buckets=collections.defaultdict(list)
 for r in items:
  if r['id']not in selected:buckets[(r['source_id'],r['type'])].append(r['id'])
 for ids in buckets.values():ids.sort(key=lambda id:hashlib.sha256((seed+id).encode()).hexdigest())
 while len(selected)<count:
  for key in sorted(buckets):
   if buckets[key]and len(selected)<count:selected.add(buckets[key].pop())
 rows=[]
 for id in sorted(selected):
  r=byid[id];rows.append({k:r[k]for k in ['id','name','source_id','type','ruleset','rarity']}|{'crafttable_id':mapped[id]['id']if id in mapped else None,'price':prices[id]})
 return {'schema_version':1,'seed':seed,'selection':'Every mapped Crafttable identity, plus deterministic source/type round-robin of hash-ranked remaining Armory records.','total_armory_records':len(items),'selected':len(rows),'supported_mapping_count':len(mapped),'unsupported_count':len(rows)-len(mapped),'source_counts':dict(collections.Counter(r['source_id']for r in rows)),'type_counts':dict(collections.Counter(r['type']for r in rows)),'artifacts':{str(p.resolve().relative_to(ROOT)):sha(p)for p in [armory,crafttable]},'records':rows}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--armory',type=Path,default=ROOT/'builds/crafttable-companion-arms-and-equipment-debug.apk');p.add_argument('--crafttable',type=Path,default=ROOT/'builds/kahns-crafttable-latest-debug.apk');p.add_argument('--count',type=int,default=1000);p.add_argument('--seed',default='kahns-armory-crafttable-interop-2026-11-28-v1');p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=sample(a.armory,a.crafttable,a.count,a.seed);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n');print(json.dumps({k:v for k,v in r.items()if k!='records'},indent=2))
