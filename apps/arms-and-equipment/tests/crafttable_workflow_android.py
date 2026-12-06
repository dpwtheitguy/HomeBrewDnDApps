#!/usr/bin/env python3
"""Two actual crafting-and-return journeys on disposable emulator-5584.
Clears QA fixtures. Uses real native confirmations for incoming acceptance,
crafting and return transfers. Initial owned items/materials are explicit test
character-sheet adjustments, not purchases or claimed free crafting inputs.
"""
import argparse,importlib.util,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];s=importlib.util.spec_from_file_location('q',ROOT/'apps/crafttable/tests/v2_android_acceptance.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True);cases=[]
try:
 for recipe,inputs,output in [('recipe:enchant-longsword',{'srd:longsword':1},'srd:longsword-plus-1'),('recipe:brew-healing',{'bg3:rogues':3,'bg3:mergrass':3},'bg3:healing')]:
  for pkg in ['org.kahns.crafttable','org.completeguide.armory']:q.shell('shell','pm','clear',pkg)
  q.launch('org.kahns.crafttable');c=q.attach('org.kahns.crafttable','https://crafttable.local/');q.launch('org.completeguide.armory');a=q.attach('org.completeguide.armory','https://armory.local/')
  pack=c.eval('data');items={r['id']:r for r in pack['items']}
  for local,qty in inputs.items():
   canonical=items[local]['catalog_item_id'];assert not a.eval('Armory.setWorkshopQuantity('+json.dumps(canonical)+','+str(qty)+')')
   assert not a.eval('Armory.sendWorkshopItem('+json.dumps(canonical)+','+str(qty)+')')
   q.wait_for(c,'JSON.parse(Workshop.pendingTransfers()).length===1');receipt=c.eval('JSON.parse(Workshop.pendingTransfers())[0].id');c.eval('refreshInbox();true')
   q.confirmed(c,q.click('Accept transfer','Array.from(byId("incoming-transfers").querySelectorAll("[data-receipt-id]")).find(row=>row.dataset.receiptId==='+json.dumps(receipt)+')'))
   assert c.eval('state.inventory['+json.dumps(local)+']')==qty
  if recipe=='recipe:enchant-longsword':
   c.eval('commit(engine.setQuantity(state,"supplies:magic",200));commit(engine.setSettings(state,{requirements:["Arcana","Smith’s Tools"]}));true')
  c.eval('openRecipe('+json.dumps(recipe)+');true');q.confirmed(c,q.click('Start crafting project'if recipe=='recipe:enchant-longsword'else'Craft now','byId("detail-body")'))
  if recipe=='recipe:enchant-longsword':
   assert c.eval('state.projects.length')==1 and c.eval('state.inventory["srd:longsword-plus-1"]||0')==0
   c.eval('closeDetail();showView("projects");byId("project-grid").querySelector(".work-hours input").value="80";'+q.click('Log hours','byId("project-grid")'))
   assert c.eval('state.inventory["supplies:magic"]||0')==0
  assert c.eval('state.inventory['+json.dumps(output)+']')==1
  for local in inputs:assert c.eval('state.inventory['+json.dumps(local)+']||0')==0
  q.confirmed(c,'transferItem(engine.items.get('+json.dumps(output)+'),1);true');receipt=c.eval('state.transfers[state.transfers.length-1].id');a=q.attach('org.completeguide.armory','https://armory.local/')
  q.wait_for(a,'JSON.parse(Armory.workshopPending()).some(r=>r.id==='+json.dumps(receipt)+')')
  q.wait_for(a,'Array.from(document.querySelectorAll("#workshop-bag [data-receipt-id]")).some(row=>row.dataset.receiptId==='+json.dumps(receipt)+')')
  a.eval(q.click('Accept into owned bag','Array.from(document.querySelectorAll("#workshop-bag [data-receipt-id]")).find(row=>row.dataset.receiptId==='+json.dumps(receipt)+')'))
  canonical=items[output]['catalog_item_id'];bag=a.eval('JSON.parse(Armory.workshopBag())');assert bag['inventory'][canonical]==1
  for local in inputs:assert bag['inventory'][items[local]['catalog_item_id']]==0
  assert c.eval('state.inventory['+json.dumps(output)+']||0')==0
  a.eval('if(!document.getElementById("workshop-bag").hidden)closeInspection();inspect('+json.dumps(canonical)+');true');text=a.eval('inspection.innerText');assert text and items[output]["name"].split(" +")[0] in text
  cases.append({'recipe_id':recipe,'inputs':inputs,'output':output,'catalog_id':canonical,'final_armory_quantity':1,'final_crafttable_quantity':0,'rendered_output':text,'passed':True})
  print('PASS '+recipe+' owned Armory inputs → actual crafting controls → exact upgraded/consumable Armory output',flush=True)
 (args.output/'results.json').write_text(json.dumps({'passed':len(cases),'cases':cases,'method':'Real native input dispatch; UI/native-confirmation accepts/crafting/return; explicit owned test fixtures; no purchase claim.'},indent=2)+'\n')
finally:
 for sock in q.sockets:
  try:sock.close()
  except Exception:pass
 for port in q.ports:q.subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],capture_output=True)
