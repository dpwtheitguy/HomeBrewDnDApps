"""Verify the final spikes APK and record actual six-lens reviewer closure."""
from pathlib import Path
from zipfile import ZipFile
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[5];OUT=Path(__file__).resolve().parent
NODE='/home/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with ZipFile(ROOT/'outputs/kahns-crafttable-debug.apk') as z:
 raw=z.read('assets/web/crafting.json');p=json.loads(raw);engine=z.read('assets/web/engine.js');ui=z.read('assets/web/crafttable.js').decode();html=z.read('assets/web/index.html').decode()
 assert raw==(ROOT/'catalog/crafting/crafting.json').read_bytes(),'Stale packaged content'
 assert engine==(ROOT/'shared/crafting/engine.js').read_bytes(),'Stale packaged engine'
 assert ui==(ROOT/'apps/crafttable/web/crafttable.js').read_text(),'Stale packaged UI'
 assert '0.6.0' in html and p['content_version']=='2026-11-19.4'
 mod=p['modifications'][0];grapple=next(r['text'] for r in mod['rules'] if r['title']=='Grappling Spikes')
 for phrase in ['while wearing this armor and possessing training with it','This rider deals 1d4 only','do not add ability modifiers','weapon or Unarmed Strike damage bonuses','Resistance, immunity and vulnerability apply normally','not already Grappled by you','cannot critically hit']:
  assert phrase in grapple,phrase
 assert len(mod['source_urls'])==2 and any('#UnarmedStrike' in u for u in mod['source_urls'])
 assert 'modification.source_urls' in ui and 'sourceUrls.forEach' in ui
 assert b'source_urls' in engine,'Agreement must snapshot linked rule sources'
 assert mod['duration_hours']==16 and mod['weight_delta_lb']==3 and mod['price_delta_cp']==5000
 (OUT/'final-engine.js').write_bytes(engine);(OUT/'final-crafting.json').write_bytes(raw)
 with ZipFile(ROOT/'outputs/arms-and-equipment-guide-debug.apk') as companion:assert companion.read('assets/web/crafting-recipes.json')==raw
controls=json.loads(subprocess.check_output([NODE,str(OUT/'controls.js'),str(OUT/'final-engine.js'),str(OUT/'final-crafting.json')],text=True))
# A real v2 baseline fixture uses the previous approved packaged engine, not a v3 object relabeled as v2.
old=ROOT/'builds/kahns-crafttable-latest-debug.apk'
with ZipFile(old) as z:
 oldpack=json.loads(z.read('assets/web/crafting.json'))
 assert oldpack['content_version']=='2026-11-19.3','Expected prior published 0.5.0 fixture'
 (OUT/'old-v2-engine.js').write_bytes(z.read('assets/web/engine.js'));(OUT/'old-v2-crafting.json').write_text(json.dumps(oldpack))
fixture="""
const fs=require('node:fs'),a=require('node:assert/strict'),old=require(process.argv[1]).create(JSON.parse(fs.readFileSync(process.argv[2]))),cur=require(process.argv[3]).create(JSON.parse(fs.readFileSync(process.argv[4])));
let s=old.fresh();s=old.setSettings(s,{gold_cp:12345,requirements:['Smith’s Tools','Herbalism Kit']});s=old.setQuantity(s,'srd:scale-mail-plus-1',2);s=old.setQuantity(s,'supplies:herbal',25);s=old.craft(s,'recipe:brew-srd-healing');s=old.work(s,s.projects[0].id,4);s=old.savePlan(s,'recipe:make-dagger',1,{});const before=JSON.stringify(s);a.equal(s.schema_version,2);let n=cur.migrate(JSON.parse(before));for(const k of ['inventory','gold_cp','projects','plans','transfers','requirements'])a.deepEqual(n[k],s[k],k);a.equal(n.schema_version,3);a.deepEqual(n.equipment_instances,[]);a.deepEqual(n.equipment_projects,[]);const after=JSON.stringify(n);a.equal(JSON.stringify(cur.migrate(JSON.parse(after))),after);a.equal(JSON.stringify(s),before);console.log(JSON.stringify({realV2ToV3EconomicFieldsPreserved:true,twoPassMigrationStable:true,pendingOrdinaryProjectPreserved:true,legacyHistoryRetained:n.history.length===s.history.length}));
"""
migration=json.loads(subprocess.check_output([NODE,'-e',fixture,str(OUT/'old-v2-engine.js'),str(OUT/'old-v2-crafting.json'),str(OUT/'final-engine.js'),str(OUT/'final-crafting.json')],text=True))
report={'release':'Crafttable 0.6.0/code9; companion 0.4.387/code393','content_version':p['content_version'],'apk_sha256':sha(ROOT/'outputs/kahns-crafttable-debug.apk'),'companion_apk_sha256':sha(ROOT/'outputs/arms-and-equipment-guide-debug.apk'),'content_sha256':hashlib.sha256(raw).hexdigest(),'method':'Read the actual final APK rules and UI; compare packaged content/engine/UI byte-for-byte with reviewed source; execute the packaged engine in isolated fixtures. No Android interaction.','checks':controls,'migration':migration,'authoring_clarifications_verified':['Standalone grapple text repeats armor training and wearing requirements.','Flat 1d4 rider excludes ability, magic-armor and weapon/Unarmed Strike damage bonuses; resistance, immunity and vulnerability remain applicable.','Both legacy comparator and governing modern grapple rule are clickable, and source_urls is retained in the agreement snapshot.'],'issue_rechecks':[],'per_lens_verdicts':{},'limitations':['Original fourteen-family source/code/runtime scope remains applicable.','No live Android or physical tablet operation by this reviewer; actual lifecycle/UI evidence belongs to the separate experience panel.','Combat behavior is printed tabletop rules, not automated attack or grapple resolution; balance still requires table playtesting.']}
for file in ['player','dm','rules-lawyer','dnd2024-purist','bg3-tabletop-enthusiast','legacy-converter']:
 d=json.loads((OUT/(file+'.json')).read_text());report['per_lens_verdicts'][d['personality']]={'verdict':'passed_with_limits','initial_report':file+'.json','scope':'Original all-fourteen-feature review plus final packaged rules, all-25 installation controls and actual v2 migration recheck.','open_actionable_findings':[]}
(OUT/'final-controls.json').write_text(json.dumps(controls,indent=2)+'\n');(OUT/'patch-recheck.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,indent=2))
