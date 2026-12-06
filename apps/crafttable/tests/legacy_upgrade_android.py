#!/usr/bin/env python3
"""Legacy agreement is persisted once, not re-adopted on every launch."""
import importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('craftqa',Path(__file__).with_name('v2_android_acceptance.py'));q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
try:
    q.shell('install','-r',str(ROOT/'outputs/kahns-crafttable-debug.apk'));q.launch('org.kahns.crafttable');d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,400))')
    original=d.eval('JSON.stringify(state)')
    revision=d.eval('state.revision')
    legacy={'schema_version':1,'revision':revision+1,'inventory':{'bg3:healing':2},'gold_cp':12345,'projects':[{'id':'project:legacy-fixture','recipe_id':'recipe:brew-srd-healing','batches':1,'total_hours':8,'hours':0,'status':'active','process_ids':['process:brew-srd-healing']}],'purchases':{},'requirements':['Herbalism Kit'],'persuasion':0,'mode':'dnd-2024'}
    error=d.eval('Workshop.save('+json.dumps(json.dumps(legacy))+','+str(revision)+')');assert not error,error
    q.shell('shell','am','force-stop','org.kahns.crafttable');q.launch('org.kahns.crafttable');d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,400))')
    persisted=d.eval('JSON.parse(Workshop.load())');assert persisted['schema_version']==3 and persisted['revision']==revision+2
    assert persisted['inventory']==legacy['inventory'] and persisted['gold_cp']==legacy['gold_cp']
    assert persisted['projects'][0]['outputs']==[{'item_id':'srd:potion-of-healing','quantity':1}]
    q.shell('shell','am','force-stop','org.kahns.crafttable');q.launch('org.kahns.crafttable');d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,400))')
    assert d.eval('JSON.parse(Workshop.load())')==persisted
    # Restore only this disposable QA fixture, retaining native CAS monotonicity.
    d.eval('commit(JSON.parse('+json.dumps(original)+'));true')
    result={'passed':1,'checks':['Legacy workshop migration persists original project agreements and resources once; restart does not re-adopt terms or increment revision again.']}
    (q.OUT/'legacy-upgrade-results.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS '+result['checks'][0])
finally:
    for sock in q.sockets:
        try:sock.close()
        except Exception:pass
    for port in q.ports:q.subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],capture_output=True)
