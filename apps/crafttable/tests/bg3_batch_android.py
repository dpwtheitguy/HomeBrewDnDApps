#!/usr/bin/env python3
"""Exercise every approved BG3 addition on the disposable Android emulator."""
import importlib.util
import json
from pathlib import Path
import re
import time
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('craftqa',Path(__file__).with_name('v2_android_acceptance.py'))
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)
ledger=json.loads((ROOT/'catalog/crafting/bg3-expansion-2026-11-18.json').read_text())
results=[]
try:
    qa.shell('install','-r',str(ROOT/'outputs/kahns-crafttable-debug.apk'))
    # Baseline companion 0.4.381 understands only the original recipe pack.
    qa.shell('install','-r','-d',str(ROOT/'builds/releases/arms-and-equipment-companion-0.4.381/arms-and-equipment-guide-debug.apk'))
    qa.launch('org.kahns.crafttable');dev=qa.attach('org.kahns.crafttable','https://crafttable.local/')
    dev.eval('new Promise(r=>setTimeout(r,500))')
    assert dev.eval('Workshop.canSendToArmory()')is False
    first=ledger['finished_craftables'][0]
    dev.eval('commit(engine.setQuantity(state,'+json.dumps(first['item_id'])+',1));true')
    before=dev.eval('JSON.stringify(state)')
    dev.eval('safe(()=>transferItem(engine.items.get('+json.dumps(first['item_id'])+'),1));true')
    assert dev.eval('JSON.stringify(state)')==before
    results.append('An older incompatible companion is rejected before any new item debit.')
    qa.shell('install','-r',str(ROOT/'outputs/arms-and-equipment-guide-debug.apk'))
    assert dev.eval('Workshop.canSendToArmory()')is True
    # Fixtures are confined to emulator5584, never a user's workshop.
    dev.eval('let fixture=engine.fresh();data.items.filter(i=>i.ruleset==="bg3"&&i.tags.includes("raw")).forEach(i=>fixture.inventory[i.id]=30);commit(fixture);true')
    original=dev.eval('state.inventory')
    rendered={}
    for row in ledger['finished_craftables']:
        recipe=json.dumps(row['recipe_id']);item=json.dumps(row['item_id'])
        dev.eval('openRecipe('+recipe+');true')
        assert dev.eval('byId("craft-now").disabled')is False,row['title']
        assert dev.eval('byId("detail-body").textContent.includes("not an official D&D 2024")'),row['title']
        assert dev.eval('engine.plan('+recipe+',state).operations.length')>=2,row['title']
        dev.eval('inspectItem(engine.items.get('+item+'));true')
        assert dev.eval('byId("detail-body").querySelectorAll(".source-link").length')>0
        assert dev.eval('byId("detail-backdrop").scrollWidth<=innerWidth'),row['title']
        rendered[row['recipe_id']]={'item_id':row['item_id'],'catalog_item_id':row['catalog_item_id'],'text':dev.eval('byId("detail-body").innerText'),'ruleset':'bg3'}
        slug=re.sub('[^a-z0-9]+','-',row['title'].lower()).strip('-')
        qa.capture(dev,'new-'+slug+'-landscape.png')
        dev.eval('openRecipe('+recipe+');true')
        qa.confirmed(dev,'byId("craft-now").click();true')
        assert dev.eval('state.inventory['+item+']')==1,row['title']
        results.append('Raw ingredients craft exactly one '+row['title']+' through real controls; full rules and source links render.')
    assert all(q<=original.get(i,0) for i,q in dev.eval('state.inventory').items() if i in original)
    for row in ledger['extraction_dependencies']:
        dev.eval('openRecipe('+json.dumps(row['recipe_id'])+');true')
        assert dev.eval('byId("craft-now").disabled')is False,row['recipe_id']
        text=dev.eval('byId("detail-body").innerText')
        assert '3 ×'in text and '1 ×'in text,row['recipe_id']
        rendered[row['recipe_id']]={'text':text,'ruleset':'bg3','kind':'extraction'}
    results.append('All eight added extraction cards render the correct three-to-one quantities.')
    dev.eval('closeDetail();clearRecipeFilters();commit(engine.setSettings(state,{mode:"dnd-2024"}));showView("recipes");true')
    assert dev.eval('document.querySelectorAll("#recipe-grid [data-recipe-id]").length')==len([r for r in qa.PACK['recipes'] if r['ruleset']=='dnd-2024'])
    assert dev.eval('byId("rules-scope").textContent.startsWith("D&D 2024")')
    dev.eval('byId("search").value="Oil of Accuracy";renderRecipes();true')
    assert dev.eval('document.querySelectorAll("#recipe-grid [data-recipe-id]").length')==0
    dev.eval('let check=engine.fresh();check.mode="dnd-2024";check.inventory["bg3:healing"]=20;check.requirements=["Herbalism Kit"];window.crossResult=engine.plan("recipe:brew-srd-healing",check).ready;true')
    assert dev.eval('window.crossResult')is False
    results.append('Every current tabletop recipe remains available, and BG3 outputs cannot satisfy tabletop ingredients.')
    # New mapped item transfer must be accepted by the new recipe-aware companion.
    dev.eval('commit(engine.setSettings(state,{mode:"bg3"}));true')
    qa.confirmed(dev,'transferItem(engine.items.get('+json.dumps(first['item_id'])+'),1);true')
    receipt=dev.eval('state.transfers[state.transfers.length-1].id')
    arm=qa.attach('org.completeguide.armory','https://armory.local/')
    arm.eval('new Promise((resolve,reject)=>{let n=0;const t=setInterval(()=>{if(document.getElementById("workshop-bag") && Array.from(document.querySelectorAll("#workshop-bag button")).some(b=>b.textContent==="Accept into owned bag")){clearInterval(t);resolve(true)}else if(n++>200){clearInterval(t);reject(Error(document.body.innerText))}},50)})')
    qa.wait_for(arm,'Array.from(document.querySelectorAll("#workshop-bag [data-receipt-id]")).some(row=>row.dataset.receiptId==='+json.dumps(receipt)+')')
    arm.eval(qa.click('Accept into owned bag','Array.from(document.querySelectorAll("#workshop-bag [data-receipt-id]")).find(row=>row.dataset.receiptId==='+json.dumps(receipt)+')'))
    assert arm.eval('JSON.parse(Armory.workshopBag()).inventory['+json.dumps(first['catalog_item_id'])+']')>=1
    results.append('A newly added mapped item transfers and is accepted by the currently built companion.')
    qa.launch('org.kahns.crafttable');dev=qa.attach('org.kahns.crafttable','https://crafttable.local/')
    qa.shell('shell','wm','size','800x1280');qa.shell('shell','wm','density','213');time.sleep(.6)
    # Density can recreate the activity: reattach before narrow captures.
    dev=qa.attach('org.kahns.crafttable','https://crafttable.local/');dev.eval('new Promise(r=>setTimeout(r,400))')
    for row in ledger['finished_craftables']:
        dev.eval('inspectItem(engine.items.get('+json.dumps(row['item_id'])+'));true');qa.paint(dev)
        assert dev.eval('byId("detail-backdrop").scrollWidth<=innerWidth'),row['title']
        slug=re.sub('[^a-z0-9]+','-',row['title'].lower()).strip('-')
        qa.capture(dev,'new-'+slug+'-portrait.png')
    results.append('All ten new finished-item cards fit the compact tablet inspection viewport.')
    (qa.OUT/'bg3-rendered-records.json').write_text(json.dumps(rendered,indent=2,ensure_ascii=False)+'\n')
    (qa.OUT/'bg3-batch-results.json').write_text(json.dumps({'passed':len(results),'checks':results,'finished_records':10,'extraction_records':8},indent=2)+'\n')
    print('\n'.join('PASS '+r for r in results),flush=True)
finally:
    qa.shell('shell','wm','size','reset');qa.shell('shell','wm','density','reset')
    for sock in qa.sockets:
        try:sock.close()
        except Exception:pass
    for port in qa.ports:qa.subprocess.run([*qa.ADB,'forward','--remove','tcp:'+port],capture_output=True)
