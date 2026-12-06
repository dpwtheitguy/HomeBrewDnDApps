#!/usr/bin/env python3
"""Idempotently retire obsolete bargaining copy from active Crafttable data.

Only known obsolete prose changes. Re-pin matching active onboarding baselines
so approved price-note maintenance does not look like a gameplay mutation.
Historical review snapshots are deliberately untouched.
"""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPLACEMENTS={
 'Shop quotes apply the disclosed campaign bargaining policy to this appraisal; they are not canonical purchase prices.': 'Guide appraisal; the same reference value is used at every shop. The DM may set a different campaign price.',
 'Pinned BG3 base value; campaign bargaining and merchant modifiers determine the quoted purchase price.': 'Pinned BG3 base value; the same reference value is used at every shop. The DM may set a different tabletop campaign price.',
}
def digest(row):return hashlib.sha256(json.dumps(row,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def normalize():
 path=ROOT/'catalog/crafting/crafting.json';pack=json.loads(path.read_text());changes=[];hashes={}
 for row in pack['items']:
  old=row.get('appraisal_note')
  if old in REPLACEMENTS:
   before=digest(row);row['appraisal_note']=REPLACEMENTS[old];after=digest(row);hashes[before]=after;changes.append({'id':row['id'],'before_sha256':before,'after_sha256':after})
 if not changes:return []
 path.write_text(json.dumps(pack,indent=2,ensure_ascii=False)+'\n')
 for ledger_path in sorted((ROOT/'catalog/crafting').rglob('*.json')):
  if ledger_path==path:continue
  ledger=json.loads(ledger_path.read_text());changed=False
  for stable_id,old_hash in ledger.get('baseline',{}).get('items',{}).items():
   if old_hash in hashes:ledger['baseline']['items'][stable_id]=hashes[old_hash];changed=True
  for row in ledger.get('new_items',[]):
   if row.get('appraisal_note') in REPLACEMENTS:row['appraisal_note']=REPLACEMENTS[row['appraisal_note']];changed=True
  if changed:ledger_path.write_text(json.dumps(ledger,indent=2,ensure_ascii=False)+'\n')
 return changes
if __name__=='__main__':print(json.dumps(normalize(),indent=2))
