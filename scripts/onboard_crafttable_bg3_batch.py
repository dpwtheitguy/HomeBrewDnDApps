#!/usr/bin/env python3
"""Append an explicitly reviewed Crafttable batch without rebuilding Armory.

Pins are local exact MediaWiki revision records. This script verifies evidence
integrity and baseline preservation; it does not interpret gameplay rules.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def digest(row):
    return hashlib.sha256(json.dumps(row,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def apply_batch(pack,ledger):
    result=deepcopy(pack)
    for source in ledger['sources']:
        cache=json.loads((ROOT/source['local_cache']).read_text())
        revision=cache['revisions'][0]
        raw=revision['slots']['main']['content']
        if (cache['pageid']!=source['page_id']or cache['title']!=source['title']or revision['revid']!=source['revision']or hashlib.sha256(raw.encode()).hexdigest()!=source['sha256']):
            raise ValueError('Source pin integrity mismatch: '+source['title'])
    for collection,baseline in ledger['baseline'].items():
        actual={row['id']:row for row in result[collection]}
        for stable_id,expected in baseline.items():
            if stable_id not in actual or digest(actual[stable_id])!=expected:raise ValueError('Baseline changed: '+stable_id)
    for collection,key in [('items','new_items'),('recipes','new_recipes'),('processes','new_processes')]:
        actual={row['id']:row for row in result[collection]}
        for row in ledger[key]:
            if row['id']in actual:
                if actual[row['id']]!=row:raise ValueError('Conflicting batch identity: '+row['id'])
            else:result[collection].append(deepcopy(row))
    # Applying an older approved batch must not roll back a later merchant/content release.
    version=lambda value: tuple(int(part) for part in re.split(r'[.-]', value))
    if version(ledger['content_version']) > version(result['content_version']):
        result['content_version']=ledger['content_version']
    if len(ledger['finished_craftables'])!=10:raise ValueError('Expected ten finished craftables')
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('ledger',type=Path);parser.add_argument('--pack',type=Path,default=ROOT/'catalog/crafting/crafting.json');parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    result=apply_batch(json.loads(args.pack.read_text()),json.loads(args.ledger.read_text()))
    if args.apply:args.pack.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(('Applied'if args.apply else'Validated')+f" reviewed batch: {len(result['items'])} items, {len(result['recipes'])} recipes.")
