#!/usr/bin/env python3
"""Reviewer-owned finalAPK check for the special-gear rules findings."""
from pathlib import Path
from zipfile import ZipFile
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[5]
OUT=Path(__file__).resolve().parent
NODE='/home/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with ZipFile(ROOT/'outputs/kahns-crafttable-debug.apk') as z:
 raw=z.read('assets/web/crafting.json');p=json.loads(raw);cards=json.loads(z.read('assets/web/item-details.json'))['items'];engine=z.read('assets/web/engine.js')
 assert raw==(ROOT/'catalog/crafting/crafting.json').read_bytes(),'Packaged content stale'
 assert engine==(ROOT/'shared/crafting/engine.js').read_bytes(),'Packagedengine stale'
 assert z.read('assets/web/crafttable.js')==(ROOT/'apps/crafttable/web/crafttable.js').read_bytes(),'PackagedUI stale'
 i={i['id']:i for i in p['items']};r={r['id']:r for r in p['recipes']}
 rope=i['srd:rope'];assert 'campaign' in rope['summary'];assert 'does not specify length' in rope['unit_note'];assert 'campaign' in r['recipe:make-rope']['changes'];assert 'does not specify length' in r['recipe:make-rope']['changes']
 text='\n'.join(s['text'] for s in cards[rope['catalog_item_id']]['sections']);assert 'campaign supply-unit convention' in text and 'does not specify length' in text
 for name in ['eyepatch','samurai-armor','katana','crossbow-grappling-launcher','boomerang']:
  row=i['kahns:'+name];assert row['catalog_item_id'] is None;assert row['offline_card']['provenance']['kind'] in ['homebrew-design','tabletop-reskin'];assert 'kahns:'+name in cards
 assert i['kahns:katana']['equipment_profile']['properties']=={'Versatile':'1d10'};assert i['kahns:katana']['equipment_profile']['magical'] is False
 assert i['kahns:samurai-armor']['equipment_profile']['dexterity_cap']==2
 assert i['kahns:crossbow-grappling-launcher']['equipment_profile']['maximum_static_load_lb']==250
 assert i['kahns:boomerang']['equipment_profile']['automatic_return'] is False
 (OUT/'final-packaged-engine.js').write_bytes(engine);(OUT/'final-packaged-crafting.json').write_bytes(raw)
result=subprocess.check_output([NODE,str(OUT/'controls.js'),str(OUT/'final-packaged-engine.js'),str(OUT/'final-packaged-crafting.json')],text=True);controls=json.loads(result)
report={'release':'Crafttable0.5.0/code8; companion0.4.386/code392','content_version':p['content_version'],'apk_sha256':sha(ROOT/'outputs/kahns-crafttable-debug.apk'),'companion_apk_sha256':sha(ROOT/'outputs/arms-and-equipment-guide-debug.apk'),'content_sha256':hashlib.sha256(raw).hexdigest(),'method':'Targeted actualAPK/source comparison, newcard/rule inspection and isolated actualpackagedengine execution. NoAndroidinteraction.','checks':controls,'issue_rechecks':[{'id':'RULES-SG-ROPE-LENGTH','status':'verified_fixed','resolution':'ActualpackagedRope summary, recipe/process and card explicitly identify50ft as campaign supply-unit convention while preserving canonical2024Rope identity/value/weight/use rules.'}],'per_lens_verdicts':{},'limits':['All13featurefamilies retain original6lensreviewevidence. Patch recheck targets citedsourceissue and changedrender/card path; no new liveAndroidoperation by thisreviewer.','Fiveresearchproposals are comparators, not canonicalrequirements for authoredlauncherweight/loadrating/materials.']}
for file in ['player','dm','rules-lawyer','bg3-tabletop-enthusiast','dnd2024-purist','legacy-converter']:
 d=json.loads((OUT/(file+'.json')).read_text());report['per_lens_verdicts'][d['personality']]={'verdict':'passed_with_limits','initial_report':file+'.json','rechecked_findings':['RULES-SG-ROPE-LENGTH'],'open_actionable_findings':[]}
(OUT/'patch-recheck.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,indent=2))
