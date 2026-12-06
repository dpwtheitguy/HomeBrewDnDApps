#!/usr/bin/env python3
"""Targeted actual-APK recheck after Rope supply-unit provenance correction."""
import hashlib,json,subprocess
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[5];OUT=Path(__file__).resolve().parent
NODE='/home/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
def sha(raw):return hashlib.sha256(raw).hexdigest()
evidence={}
for file in ['outputs/kahns-crafttable-debug.apk','outputs/arms-and-equipment-guide-debug.apk']:
 p=ROOT/file
 with ZipFile(p) as z:
  raw=z.read('assets/web/crafting.json' if 'kahns' in file else 'assets/web/crafting-recipes.json');pack=json.loads(raw)
  assert raw==(ROOT/'catalog/crafting/crafting.json').read_bytes()
  evidence[file]={'sha256':sha(p.read_bytes()),'content_sha256':sha(raw),'matches_source':True}
  if 'kahns' in file:
   for name in ['engine.js','crafting.json','item-details.json']:(OUT/('patch-'+name)).write_bytes(z.read('assets/web/'+name))
   assert z.read('assets/web/engine.js')==(ROOT/'shared/crafting/engine.js').read_bytes()
   assert z.read('assets/web/crafttable.js')==(ROOT/'apps/crafttable/web/crafttable.js').read_bytes()
   cards=json.loads(z.read('assets/web/item-details.json'))
   rope=next(i for i in pack['items'] if i['id']=='srd:rope');assert rope['source_value_cp']==100 and rope['unit']=='50-ft length'
   assert 'campaign supply-unit convention' in rope['unit_note'] and 'does not specify length' in rope['unit_note']
   unit=next(s['text'] for s in cards['items'][rope['catalog_item_id']]['sections'] if s['title']=='Crafttable supply unit');assert unit==rope['unit_note']
   recipe=next(r for r in pack['recipes'] if r['id']=='recipe:make-rope');assert 'campaign defines its supply unit' in recipe['changes'];assert recipe['physical_materials_required']
   evidence[file]['rope_unit_disclosure_matches_item_and_card']=True
import os
env=dict(os.environ,PANEL_PACK=str(OUT/'patch-crafting.json'),PANEL_ENGINE=str(OUT/'patch-engine.js'),PANEL_RESULTS=str(OUT/'patch-probe-results.json'))
result=subprocess.check_output([NODE,str(OUT/'probe.js')],env=env,text=True);checks=json.loads(result);assert all(x['status']=='passed' for x in checks.values())
roles=['Database Admin','Exploit Hunter','Quartermaster','Campaign Tinkerer','Kahn’s Suite Architect']
report={'release':'Crafttable0.5.0/code8; companion0.4.386/code392','content_version':pack['content_version'],'artifacts':evidence,'method':'Actual rebuilt APK extraction, shared-content/UI/engine correspondence, packaged Rope card provenance and isolated packaged-engine controls. No Android interaction.','checks':checks,'targeted_patch':'Rope50ft is now explicitly a campaign supply-unit convention; published price/weight retained. No quantity/time/mechanics change. New unit_note validator/builder/schema inspected.','per_lens_verdicts':{who:{'verdict':'passed_with_limits','reason':'Original full13-feature report remains applicable. Targeted rebuilt-APK supply-unit correction and all135recipe/control probes passed.'} for who in roles},'findings':[],'limitations':['Original per-lens source/runtime limits still apply.','No live Android or physical-device test by this reviewer.','Five local item definitions remain deliberately unmapped to Armory; canonical Rope transfer keeps one coil under this pack’s disclosed campaign convention.']}
(OUT/'patch-recheck.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(evidence,indent=2))
