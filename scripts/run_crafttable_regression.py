#!/usr/bin/env python3
"""Run repeatable Crafttable regressions; Android uses disposable emulator-5584 only.

The Android fixtures mutate that emulator's workshop and companion bag. Never
point them at the user's visible emulator or tablet. Personality reports remain
separate: this runner cannot generate reviewer approval.
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--suite',choices=['unit','android'],default='unit')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
node=shutil.which('node') or str(Path('/home/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'))
python_tests=['content','bg3_expansion','merchant','plus_one','special_gear','armor_modification_content','inline_cards','personality_gate','shared_item_clarifications','publisher_regression']
node_tests=['engine','plus_one_engine','special_gear_engine','equipment_instances','shared_item_clarifications']
android_tests=['v2_android_acceptance','exchange_recovery','armor_customization_android','special_gear_android','panel_regressions_android','regional_android','legacy_upgrade_android','plus_one_android','bg3_batch_android','presentation_android','usability_031_android']
if args.suite=='unit':
 jobs=[(name,[sys.executable,f'apps/crafttable/tests/{name}.test.py']) for name in python_tests]
 jobs += [(name,[node,f'apps/crafttable/tests/{name}.test.js']) for name in node_tests]
 jobs += [('shared-content-quotes',[node,'apps/arms-and-equipment/tests/shared_content_quotes.test.js'])]
 jobs += [('armor-use-context',[node,'apps/arms-and-equipment/tests/armor_use_context.test.js'])]
 jobs += [('armory-exchange-burst',[node,'apps/arms-and-equipment/tests/workshop_exchange_burst.test.js'])]
 jobs += [('shared-content-database',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_shared_content*.py'])]
 jobs += [('native-fixture-preflight',[sys.executable,'-m','unittest','discover','-s','apps/content-tests/tests','-p','test_*.py'])]
 jobs += [('research-prototype',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_crafting_blueprint_research.py'])]
else:
 subprocess.run(['adb','-s','emulator-5584','get-state'],check=True,capture_output=True)
 jobs=[(name,[sys.executable,f'apps/crafttable/tests/{name}.py']) for name in android_tests]
artifacts={}
for rel in ['outputs/kahns-crafttable-debug.apk','outputs/arms-and-equipment-guide-debug.apk','catalog/crafting/crafting.json']:
 p=ROOT/rel
 if p.exists():artifacts[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
report={'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'suite':args.suite,'artifacts':artifacts,'jobs':[]}
for name,command in jobs:
 folder=out/name;folder.mkdir(exist_ok=True);env=dict(os.environ)
 # Recovery explicitly extends the base transfer result, rather than assuming
 # an unrelated historical test folder contains a compatible results.json.
 env['CRAFTTABLE_QA_OUTPUT']=str(out/'v2_android_acceptance' if name=='exchange_recovery' else folder)
 started=time.monotonic()
 with (folder/'run.log').open('w') as log:
  result=subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
 unexpected_skips=bool(re.search(r'OK \(skipped=|^SKIP(?:PED)?\b', (folder/'run.log').read_text(), re.MULTILINE))
 row={'name':name,'process_exit_code':result.returncode,'unexpected_skips':unexpected_skips,'exit_code':result.returncode or int(unexpected_skips),'seconds':round(time.monotonic()-started,2),'log':str(folder/'run.log')};report['jobs'].append(row)
 print(('PASS ' if row['exit_code']==0 else 'FAIL ')+name,flush=True)
 (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
report['passed']=sum(j['exit_code']==0 for j in report['jobs']);report['failed']=len(jobs)-report['passed']
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
sys.exit(bool(report['failed']))
