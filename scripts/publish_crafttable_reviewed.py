#!/usr/bin/env python3
"""Publish already-built local test artifacts after full-panel acceptance.
Does not rebuild, install, push Git or change the frozen Armory beta.
"""
import argparse,hashlib,json,shutil,re
from pathlib import Path
from zipfile import ZipFile
from check_crafttable_personalities import ROOT,check
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('report',type=Path);args=parser.parse_args()
report_bytes=args.report.read_bytes();report=json.loads(report_bytes);coverage=check(report)
report_path=str(args.report.resolve().relative_to(ROOT))
report_hash=hashlib.sha256(report_bytes).hexdigest()
if not isinstance(report.get('limitations'),list):raise ValueError('Review limitations must be a list')
artifacts=[('outputs/kahns-crafttable-debug.apk','builds/kahns-crafttable-latest-debug.apk'),('outputs/arms-and-equipment-guide-debug.apk','builds/crafttable-companion-arms-and-equipment-debug.apk'),('outputs/shared-content/kahns-content.zip','builds/kahns-content-latest.zip'),('outputs/shared-content/content-manifest.json','builds/kahns-content-latest.manifest.json')]
# Both apps must ship exactly the independently installable reference pack.
pack=(ROOT/artifacts[2][0]).read_bytes();manifest=(ROOT/artifacts[3][0]).read_bytes()
for source,_ in artifacts[:2]:
 with ZipFile(ROOT/source)as apk:
  if apk.read('assets/shared-content.zip')!=pack or apk.read('assets/shared-content-manifest.json')!=manifest:
   raise ValueError(source+': shared library differs from release master')
# Reject malformed prior metadata before replacing any release file.
library=json.loads(manifest)
for key in ['content_version','database_sha256']:
 if not isinstance(library.get(key),str):raise ValueError('Invalid library '+key)
previous_certificates={}
for _,destination in artifacts:
 dst=ROOT/destination
 if dst.suffix=='.apk':
  certificate=Path(str(dst)+'.review.json')
  if certificate.exists():
   try:old=json.loads(certificate.read_text())
   except (ValueError,UnicodeError)as error:raise ValueError('Invalid existing review metadata; release unchanged: '+str(certificate))from error
   if not isinstance(old,dict)or not isinstance(old.get('apk_sha256',''),str):raise ValueError('Invalid existing review metadata; release unchanged: '+str(certificate))
   previous_certificates[destination]=old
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
 if dst.suffix=='.apk':
  certificate=Path(str(dst)+'.review.json')
  if certificate.exists():
   old=previous_certificates[destination];old_apk=old.get('apk_sha256','')
   if old_apk!=digest:
    archive_id=old_apk if re.fullmatch(r'[a-f0-9]{64}',old_apk)else hashlib.sha256(certificate.read_bytes()).hexdigest()
    archive=ROOT/'builds/releases'/('archived-apk-'+archive_id[:16]);archive.mkdir(parents=True,exist_ok=True)
    shutil.copy2(certificate,archive/certificate.name)
  certificate.write_text(json.dumps({'scope':'Crafttable feature acceptance and shared-library interoperability; source/gameplay limits are in the reviewer reports.','verdict':'passed_with_limits','apk_sha256':digest,'content_version':library['content_version'],'database_sha256':library['database_sha256'],'report':report_path,'report_sha256':report_hash,'coverage':coverage,'limitations':report['limitations']},indent=2,ensure_ascii=False)+'\n')
 print(destination)
sums.write_text(''.join(digest+'  '+name+'\n'for name,digest in sorted(checksums.items())))
