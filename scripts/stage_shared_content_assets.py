#!/usr/bin/env python3
"""Stage the SAME immutable content pack into either Android host."""
import argparse,hashlib,json,shutil
from pathlib import Path
from zipfile import ZipFile
p=argparse.ArgumentParser(description=__doc__);p.add_argument('content',type=Path);p.add_argument('assets',type=Path);a=p.parse_args();m=json.loads((a.content/'content-manifest.json').read_text());db=a.content/'kahns-content.db'
if hashlib.sha256(db.read_bytes()).hexdigest()!=m['database_sha256']or db.stat().st_size!=m['bytes']:raise SystemExit('Shared content database hash/size mismatch')
with ZipFile(a.content/'kahns-content.zip')as z:
 if z.read('content-manifest.json')!=(a.content/'content-manifest.json').read_bytes()or hashlib.sha256(z.read('kahns-content.db')).hexdigest()!=m['database_sha256']:raise SystemExit('Shared pack/database mismatch')
a.assets.mkdir(parents=True,exist_ok=True)
shutil.copyfile(a.content/'kahns-content.zip',a.assets/'shared-content.zip');shutil.copyfile(a.content/'content-manifest.json',a.assets/'shared-content-manifest.json');print('Staged shared content '+m['content_version']+' '+m['database_sha256'])
