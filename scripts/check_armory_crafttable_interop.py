#!/usr/bin/env python3
"""Validate recorded focused interoperability evidence; does not run reviewers.
This gate is not full Armory content/source certification. Explicit Armory-only
follow-ups are allowed only on IDs outside the supported Crafttable mapping.
"""
import argparse,hashlib,json
from pathlib import Path
from zipfile import ZipFile
from shared_content_tools import read_document
if not __debug__:raise RuntimeError('Run the evidence gate without Python optimization.')
ROOT=Path(__file__).resolve().parents[1]
ROLES={'Player','DM','Rules Lawyer','Legacy Converter','Database Admin','Kahn’s Suite Architect','Quartermaster','Exploit Hunter','Visual Presentation','Device & Platform Reviewer','Apprentice Crafter'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(d):
 assert d['scope']=='1000-item-focused-interoperability'
 assert d['verdict']=='passed_interoperability_with_limits'
 def ref(row):
  p=(ROOT/row['path']).resolve();assert p.is_relative_to(ROOT)and p.is_file(),row
  assert sha(p)==row['sha256'],str(p)+' changed';return p
 artifacts={a['path']:ref(a)for a in d['artifacts']}
 armory_hash=sha(artifacts['outputs/arms-and-equipment-guide-debug.apk']);cf=artifacts['outputs/kahns-crafttable-debug.apk'];cf_hash=sha(cf)
 pack=json.loads(read_document(cf,'web/crafting.json'))
 mapped={r['catalog_item_id']for r in pack['items']if r['catalog_item_id']}
 sample=json.loads(ref(d['sample']).read_text());ids={r['id']for r in sample['records']}
 assert len(ids)==len(sample['records'])==1000 and mapped<=ids
 assert {r['id']for r in sample['records']if r['crafttable_id']}==mapped
 native=json.loads(ref(d['native']).read_text());assert native['passed']==7 and armory_hash in json.dumps(native)and cf_hash in json.dumps(native)
 for field in ['transfers_out','transfers_back']:
  assert len(native[field])==len(mapped)and {r['id']for r in native[field]}==mapped
  assert all(not r['error']and 1<=r['quantity']<=3 for r in native[field])
 for negative in d['native_negatives']:
  rows=json.loads(ref(negative).read_text());assert len(rows)==len(ids-mapped)and {r['id']for r in rows}==ids-mapped and all(r['ok']for r in rows)
 for capture in d['captures']:
  lines=ref(capture).read_text().splitlines();rows=[json.loads(line)for line in lines[1:]]
  assert len(rows)==1000 and {r['expected']for r in rows}==ids
  assert all(r['screen']and r['screen']['id']==r['expected']and r['screen']['overflow']<=0 and not r['screen']['mismatchedRules']for r in rows)
 assert len(d['captures'])==2
 for evidence in d['evidence']:ref(evidence)
 names=[]
 for row in d['reviews']:
  names.append(row['personality']);body=json.loads(ref(row['report']).read_text());assert body.get('personality')==row['personality']
  ledger=json.loads(ref(row['coverage']).read_text());ledger=ledger.get('records',ledger.get('ledger',[]))if isinstance(ledger,dict)else ledger
  assert len(ledger)==1000 and {r['id']for r in ledger}==ids
  final=json.loads(ref(row['recheck']).read_text());verdict=final['per_lens_verdicts'][row['personality']]['verdict'];assert verdict.startswith('passed')
  assert armory_hash in json.dumps(final)and cf_hash in json.dumps(final)
 assert len(names)==len(ROLES)and set(names)==ROLES
 for finding in d['open_armory_only_findings']:
  assert finding['status']=='open'and finding['id']and finding['affected_id']in ids-mapped and finding['scope']=='armory-content-only'
 assert d['lessons']and d['limitations']
 return {'sample':1000,'mapped':len(mapped),'safe_unsupported':len(ids-mapped),'rendered_states':2000,'reviewer_lenses':len(names),'open_armory_only_findings':len(d['open_armory_only_findings']),'verdict':d['verdict']}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('report',type=Path);a=p.parse_args()
 try:print(json.dumps(check(json.loads(a.report.read_text())),indent=2))
 except (AssertionError,KeyError,ValueError,OSError)as e:p.exit(1,str(e)+'\n')
