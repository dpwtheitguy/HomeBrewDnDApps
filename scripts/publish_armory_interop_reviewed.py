#!/usr/bin/env python3
"""Publish only the reviewed Armory interoperability TEST companion locally.
Preserves the frozen Armory beta and unchanged Crafttable build. The focused
report may explicitly retain Armory-only findings; this is not full content QA.
Does not push Git or install on any user device.
"""
import argparse,hashlib,json,shutil
from pathlib import Path
from check_armory_crafttable_interop import ROOT,check,sha
p=argparse.ArgumentParser(description=__doc__);p.add_argument('report',type=Path);a=p.parse_args();body=json.loads(a.report.read_text());check(body)
source=ROOT/'outputs/arms-and-equipment-guide-debug.apk';dest=ROOT/'builds/crafttable-companion-arms-and-equipment-debug.apk';checksum=Path(str(dest)+'.sha256')
if dest.exists()and sha(dest)!=sha(source):
 archive=ROOT/'builds/releases'/('archived-apk-'+sha(dest)[:16]);archive.mkdir(parents=True,exist_ok=True);shutil.copy2(dest,archive/dest.name)
 if checksum.exists():shutil.copy2(checksum,archive/checksum.name)
shutil.copy2(source,dest);checksum.write_text(sha(dest)+'  '+dest.name+'\n')
Path(str(dest)+'.review.json').write_text(json.dumps({'scope':body['scope'],'verdict':body['verdict'],'armory_version':body['versions']['armory'],'apk_sha256':sha(dest),'report':str(a.report.resolve().relative_to(ROOT)),'report_sha256':sha(a.report),'open_armory_only_findings':[f['id']for f in body['open_armory_only_findings']]},indent=2)+'\n');print(dest)
