#!/usr/bin/env python3
"""Validate recorded human/agent review coverage, not synthesize reviewer approval.

Reports and evidence must already exist. Missing roles, omitted features, open
findings, modified evidence, or stale APK/content fingerprints fail closed.
"""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CONTRACT=ROOT/'apps/crafttable/tests/feature-review-contract.json'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check(report,root=ROOT):
 contract=json.loads((root/'apps/crafttable/tests/feature-review-contract.json').read_text())
 errors=[]
 def need(value,message):
  if not value:errors.append(message)
 def evidence(row,context):
  need(isinstance(row,dict),context+': invalid evidence')
  if not isinstance(row,dict):return
  path=row.get('path','');p=(root/path).resolve()
  # A clean checkout has the reviewed release files, not the local build cache.
  # Never conceal an existing, changed local artifact by falling back.
  published={'outputs/kahns-crafttable-debug.apk':'builds/kahns-crafttable-latest-debug.apk','outputs/arms-and-equipment-guide-debug.apk':'builds/crafttable-companion-arms-and-equipment-debug.apk','outputs/shared-content/kahns-content.zip':'builds/kahns-content-latest.zip','outputs/shared-content/content-manifest.json':'builds/kahns-content-latest.manifest.json'}
  if not p.exists() and path in published:p=(root/published[path]).resolve()
  need(bool(path) and p.is_relative_to(root.resolve()) and p.is_file(),context+': missing evidence '+path)
  if path and p.is_relative_to(root.resolve()) and p.is_file():need(sha(p)==row.get('sha256'),context+': changed evidence '+path)
 need(report.get('schema_version')==1,'Unsupported review report')
 need(report.get('verdict')=='approved','Panel has not approved this release')
 for artifact in report.get('artifacts',[]):evidence(artifact,'artifact')
 artifact_paths={a.get('path') for a in report.get('artifacts',[])}
 current_apk_hash=next((a.get('sha256') for a in report.get('artifacts',[]) if a.get('path')=='outputs/kahns-crafttable-debug.apk'),None)
 need({'outputs/kahns-crafttable-debug.apk','outputs/arms-and-equipment-guide-debug.apk','catalog/crafting/crafting.json'}<=artifact_paths,'Missing current APK/content fingerprints')
 reviews=report.get('reviews',[]);need(isinstance(reviews,list),'Reviews must be a list')
 if not isinstance(reviews,list):reviews=[]
 names=[r.get('personality') for r in reviews]
 need(len(names)==len(set(names)),'Duplicate personality verdict')
 need(set(names)==set(contract['personalities']),'Missing or unknown personalities: '+str(sorted(set(contract['personalities'])-set(names))))
 extras=report.get('additional_reviews',[])
 need(isinstance(extras,list),'Additional reviews must be a list')
 if not isinstance(extras,list):extras=[]
 extra_names=[r.get('personality') for r in extras]
 need(len(extra_names)==len(set(extra_names)) and set(extra_names)<= {'Legacy Converter'},'Unknown or duplicate additional personality')
 if report.get('legacy_conversion_required'):
  need('Legacy Converter' in extra_names,'Missing required Legacy Converter review')
 for r in reviews+extras:
  who=r.get('personality','?');need(r.get('verdict') in ['passed','passed_with_limits'],who+': not approved')
  refs=r.get('reports',[]);need(bool(refs),who+': missing actual reviewer report')
  for ref in refs:evidence(ref,who)
  named_report=False
  for ref in refs:
   p=(root/ref.get('path','')).resolve()
   if p.is_relative_to(root.resolve()) and p.is_file():
    try:
     body=json.loads(p.read_text())
     named_report=named_report or body.get('reviewer',body.get('personality'))==who
    except (ValueError,AttributeError):pass
  need(named_report,who+': no report actually names this personality')
  acceptance=r.get('acceptance',{})
  evidence(acceptance,who+' final verdict')
  p=(root/acceptance.get('path','')).resolve()
  if p.is_relative_to(root.resolve()) and p.is_file():
   try:
    value=json.loads(p.read_text())
    need(bool(current_apk_hash) and current_apk_hash in json.dumps(value),who+': final reviewer approved a different APK')
    for component in acceptance.get('pointer','').strip('/').split('/'):
     key=component.replace('~1','/').replace('~0','~')
     value=value[int(key)] if isinstance(value,list) else value[key]
    need(value==acceptance.get('value') and isinstance(value,str) and value.startswith('passed'),who+': final reviewer verdict is not a pass')
   except (ValueError,KeyError,TypeError,IndexError):need(False,who+': missing final reviewer verdict pointer')
  coverage=r.get('features',{})
  need(set(coverage)==set(contract['features']),who+': incomplete feature dispositions')
  for feature,disposition in coverage.items():
   need(isinstance(disposition,dict),who+'/'+feature+': invalid disposition')
   if not isinstance(disposition,dict):continue
   need(disposition.get('status') in ['reviewed','not_applicable'],who+'/'+feature+': unreviewed')
   need(bool(disposition.get('reason')),who+'/'+feature+': missing evidence or applicability reason')
  need(isinstance(r.get('limitations'),list),who+': missing limitations')
 for finding in report.get('findings',[]):
  need(finding.get('status') in ['verified_fixed','deferred_recommendation','not_a_defect'],finding.get('id','?')+': unresolved finding')
  need(bool(finding.get('resolution')),finding.get('id','?')+': missing disposition')
  if finding.get('status')=='verified_fixed':
   need(bool(finding.get('recheck')),finding.get('id','?')+': missing reviewer recheck')
   if finding.get('recheck'):evidence(finding['recheck'],finding.get('id','?'))
 need(bool(report.get('lessons')), 'Missing onboarding/reviewer/regression lessons')
 if errors:raise ValueError('\n'.join(errors))
 return {'personalities':len(names),'features':len(contract['features']),'dispositions':len(names)*len(contract['features']),'verdict':report['verdict']}
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('report',type=Path);args=parser.parse_args()
 try:print(json.dumps(check(json.loads(args.report.read_text())),indent=2))
 except (ValueError,OSError,KeyError,TypeError) as exc:parser.exit(1,str(exc)+'\n')
