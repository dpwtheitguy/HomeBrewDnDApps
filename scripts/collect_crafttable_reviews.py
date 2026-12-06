#!/usr/bin/env python3
"""Index existing, uniformly shaped personality reports and their final rechecks.
This records reviewer verdicts; it does not manufacture them or close findings.
"""
import argparse,json,re
from pathlib import Path
from check_crafttable_personalities import ROOT,check,sha
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('panel',type=Path);parser.add_argument('--legacy-conversion',action='store_true');args=parser.parse_args()
panel=args.panel.resolve();contract=json.loads((ROOT/'apps/crafttable/tests/feature-review-contract.json').read_text());reviews=[];extra=[];issues={}
def ref(path):return {'path':str(path.resolve().relative_to(ROOT)),'sha256':sha(path)}
# Review scheduling may group several lenses or give builders their own directories.
# Only directories with an explicit final reviewer recheck can contribute approval.
for final_path in sorted(panel.rglob('patch-recheck.json')):
 group=str(final_path.parent.relative_to(panel));final=json.loads(final_path.read_text())
 if sha(ROOT/'outputs/kahns-crafttable-debug.apk') not in json.dumps(final):raise ValueError(group+': reviewer recheck belongs to another APK')
 for file in sorted(final_path.parent.glob('*.json')):
  original=json.loads(file.read_text())
  if not isinstance(original,dict):continue
  who=original.get('personality')
  if who not in contract['personalities']+['Legacy Converter']:continue
  verdict=final['per_lens_verdicts'][who]['verdict']
  if not verdict.startswith('passed'):raise ValueError(who+': reviewer has not approved')
  row={'personality':who,'verdict':'passed_with_limits','reports':[ref(file),ref(final_path)],'acceptance':dict(ref(final_path),pointer='/per_lens_verdicts/'+who+'/verdict',value=verdict),'features':original['features'],'limitations':original['limitations']}
  (extra if who=='Legacy Converter' else reviews).append(row)
  for issue in original.get('findings',[]):
   id=issue['id']
   closure=next((i for i in final.get('issue_rechecks',[]) if i['id']==id),None)
   if closure is None or closure.get('status')!='verified_fixed':raise ValueError(id+': no actual reviewer closure')
   issues[id]={'id':id,'status':'verified_fixed','resolution':closure.get('evidence',closure.get('resolution','Reviewer verified fix in final APK.')),'recheck':ref(final_path),'initial_finding':issue}
pack=json.loads((ROOT/'catalog/crafting/crafting.json').read_text())
summary={'schema_version':1,'version':re.search(r'android:versionName="([^"]+)"',(ROOT/'apps/crafttable/AndroidManifest.xml').read_text()).group(1),'content_version':pack['content_version'],'verdict':'approved','execution':'Named lens reports were collected from actual reviewer turns; original-build observations and final packaged rechecks remain separate. Agent scheduling is documented in the individual reports.','scope':{k:len(pack[k]) for k in ['items','recipes','processes','shops']},'artifacts':[ref(ROOT/p) for p in ['outputs/kahns-crafttable-debug.apk','outputs/arms-and-equipment-guide-debug.apk','catalog/crafting/crafting.json']],'reviews':reviews,'legacy_conversion_required':args.legacy_conversion,'additional_reviews':extra,'findings':list(issues.values()),'lessons':{'onboarding':'Separate cultural reskins, legacy adaptations, campaign supply units and source-listed facts; preserve actual component ownership and show full local item cards.','agents':'All required personality matrices plus Legacy Converter when conversion is required; record engine/source evidence separately from Android interaction.','regressions':'Inline-card schema/provenance negatives; exact requested gear mechanics; material gates; reusable components; unmapped transfer rejection; actual icon-author credits; compact item-card inspection.'},'limitations':['Physical SM-T290, API23 runtime, TalkBack and iOS remain unverified. See individual scope/method limits.','Five new local item designs can be crafted and inspected here but are not mapped for Armory transfer yet. Hook and Rope retain canonical identities.']}
if pack.get('modifications'):
 summary['scope']['modifications']=len(pack['modifications'])
 summary['scope']['save_schema_version']=3
 summary['lessons']['owned_equipment']='Preserve one owner per armor instance, original magical base identity and personal notes; migrate real v2 history once; snapshot installation terms and source URLs; test safe undo, reservations, lock/duplicate guards and bounded save growth.'
 summary['limitations'].append('Owned/customized equipment instances remain separate from aggregate quantities and cannot be flattened into ordinary Armory transfers. Installation removal/salvage is not implemented.')
if (ROOT/'outputs/shared-content/content-manifest.json').exists():
 manifest=json.loads((ROOT/'outputs/shared-content/content-manifest.json').read_text())
 summary['shared_library']={'version':manifest['content_version'],'database_sha256':manifest['database_sha256'],'scope':'Identical reference copies; private saves remain app-owned.'}
 summary['artifacts'] += [ref(ROOT/p) for p in ['outputs/shared-content/content-manifest.json','outputs/shared-content/kahns-content.zip']]
 summary['lessons']['shared_library']='See docs/shared-content/regression-lessons.md: coherent semantic mutations, prepared projection coverage/types, old owned-armor eligibility, typed family prices and visible repair controls.'
 summary['limitations'].append('Arbitrary custom campaign requirement retirement needs an explicit future save migration; current shipped vocabulary is retained. The full native importer matrix ran separately in each app against its installed production repository. Both-app save migration and representative UI checks are separate evidence.')
check(summary);dest=panel/'summary.json';dest.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n');print(dest)
