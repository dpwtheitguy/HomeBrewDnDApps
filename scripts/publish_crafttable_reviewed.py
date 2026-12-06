#!/usr/bin/env python3
"""Publish already-built local test artifacts after full-panel acceptance.
Does not rebuild, install, push Git or change the frozen Armory beta.
"""
import argparse,hashlib,json,shutil
from pathlib import Path
from zipfile import ZipFile
from check_crafttable_personalities import ROOT,check
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('report',type=Path);args=parser.parse_args()
check(json.loads(args.report.read_text()))
artifacts=[('outputs/kahns-crafttable-debug.apk','builds/kahns-crafttable-latest-debug.apk'),('outputs/arms-and-equipment-guide-debug.apk','builds/crafttable-companion-arms-and-equipment-debug.apk'),('outputs/shared-content/kahns-content.zip','builds/kahns-content-latest.zip'),('outputs/shared-content/content-manifest.json','builds/kahns-content-latest.manifest.json')]
# Both apps must ship exactly the independently installable reference pack.
pack=(ROOT/artifacts[2][0]).read_bytes();manifest=(ROOT/artifacts[3][0]).read_bytes()
for source,_ in artifacts[:2]:
 with ZipFile(ROOT/source)as apk:
  if apk.read('assets/shared-content.zip')!=pack or apk.read('assets/shared-content-manifest.json')!=manifest:
   raise ValueError(source+': shared library differs from release master')
checksums={}
sums=ROOT/'builds/SHA256SUMS'
if sums.exists():
 for line in sums.read_text().splitlines():
  if line.strip():digest,name=line.split(None,1);checksums[name.lstrip('*')]=digest
for source,destination in artifacts:
 src,dst=ROOT/source,ROOT/destination;digest=hashlib.sha256(src.read_bytes()).hexdigest()
 if dst.exists():
  old_hash=hashlib.sha256(dst.read_bytes()).hexdigest()
  if old_hash!=digest:
   prefix='archived-apk-'if dst.suffix=='.apk'else'archived-content-'
   archive=ROOT/'builds/releases'/(prefix+old_hash[:16]);archive.mkdir(parents=True,exist_ok=True)
   shutil.copy2(dst,archive/dst.name)
   checksum=Path(str(dst)+'.sha256')
   if checksum.exists():shutil.copy2(checksum,archive/checksum.name)
 staged=dst.with_name(dst.name+'.publishing');shutil.copy2(src,staged)
 if hashlib.sha256(staged.read_bytes()).hexdigest()!=digest:raise ValueError('Staged release differs: '+destination)
 staged.replace(dst)
 Path(str(dst)+'.sha256').write_text(digest+'  '+dst.name+'\n')
 checksums[dst.name]=digest
 print(destination)
sums.write_text(''.join(digest+'  '+name+'\n'for name,digest in sorted(checksums.items())))
