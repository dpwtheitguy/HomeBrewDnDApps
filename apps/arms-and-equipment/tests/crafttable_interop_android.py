#!/usr/bin/env python3
"""All-mapping native interoperability on disposable emulator-5584 only.

Calls real Java bridges, intents, persisted engine commits and native receipts.
Bulk matrix bypasses button/confirmation interaction; representative UI checks
are separate. Clears only the dedicated QA emulator's app fixtures.
"""
import argparse,importlib.util,json,time,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('q',ROOT/'apps/crafttable/tests/v2_android_acceptance.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sample',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
sample=json.loads(args.sample.read_text());rows=sample['records'];mapped=[r for r in rows if r['crafttable_id']];unsupported=[r for r in rows if not r['crafttable_id']];checks=[]
def passed(label):checks.append(label);print('PASS '+label,flush=True)
try:
 for pkg in ['org.kahns.crafttable','org.completeguide.armory']:q.shell('shell','pm','clear',pkg)
 q.launch('org.kahns.crafttable');c=q.attach('org.kahns.crafttable','https://crafttable.local/')
 q.launch('org.completeguide.armory');a=q.attach('org.completeguide.armory','https://armory.local/')
 c.socket.settimeout(120);a.socket.settimeout(120)
 a.eval('window.interopMapped='+json.dumps(mapped)+';window.interopUnsupported='+json.dumps(unsupported)+';true')
 c.eval('window.interopMapped='+json.dumps(mapped)+';window.interopUnsupported='+json.dumps(unsupported)+';commit(engine.fresh());true')
 negatives=a.eval('''(()=>{const before=Armory.workshopBag();return interopUnsupported.map(row=>{const set=Armory.setWorkshopQuantity(row.id,1),send=Armory.sendWorkshopItem(row.id,1);return {id:row.id,ok:!!set&&!!send&&Armory.workshopBag()===before&&!Armory.supportsWorkshopItem(row.id),set_error:set,send_error:send};});})()''')
 assert all(r['ok']for r in negatives),[r for r in negatives if not r['ok']]
 (out/'unsupported-native.json').write_text(json.dumps(negatives,indent=2)+'\n');passed(f'All{len(negatives)}unsupported Armory IDs reject record/send without bag mutation and expose no supported-pack claim')
 cfneg=c.eval('''(()=>{const before=JSON.stringify(state);return interopUnsupported.map((row,i)=>{let error='';try{engine.receiveTransfer(state,{type:'kahns-item-transfer',version:1,id:'interop:unsupported:'+i,source:'armory',destination:'crafttable',catalog_item_id:row.id,quantity:1,ruleset:row.ruleset==='bg3'?'bg3':'dnd-2024'});}catch(e){error=e.message;}return {id:row.id,ok:!!error&&JSON.stringify(state)===before,error};});})()''')
 assert all(r['ok']for r in cfneg);(out/'unsupported-crafttable.json').write_text(json.dumps(cfneg,indent=2)+'\n');passed('All unsupported incoming IDs also reject in the packaged Crafttable engine without state mutation')
 seed=a.eval('interopMapped.map(row=>({id:row.id,error:Armory.setWorkshopQuantity(row.id,3),supported:Armory.supportsWorkshopItem(row.id)}))')
 assert all(not r['error']and r['supported']for r in seed),seed
 before_bag=a.eval('JSON.parse(Armory.workshopBag())');before_c=c.eval('JSON.stringify(state)')
 sends=a.eval('interopMapped.map((row,i)=>({id:row.id,quantity:1+i%3,error:Armory.sendWorkshopItem(row.id,1+i%3)}))')
 assert all(not r['error']for r in sends),sends
 expected={r['id']:r['quantity']for r in sends};sent=a.eval('JSON.parse(Armory.workshopBag()).sent');incoming_ids=[id for id,r in sent.items()if r['catalog_item_id']in expected]
 assert len(incoming_ids)==len(mapped)
 q.wait_for(c,'JSON.parse(Workshop.pendingTransfers()).length==='+str(len(mapped)))
 incoming=c.eval('JSON.parse(Workshop.pendingTransfers())');assert {r['catalog_item_id']for r in incoming}==set(expected)
 accepted=c.eval('''JSON.parse(Workshop.pendingTransfers()).map(envelope=>{commit(engine.receiveTransfer(state,envelope));const error=Workshop.ackTransfer(envelope.id);return {id:envelope.catalog_item_id,receipt:envelope.id,error};})''')
 assert all(not r['error']for r in accepted);assert c.eval('JSON.parse(Workshop.pendingTransfers()).length')==0
 inventory=c.eval('state.inventory');bag=a.eval('JSON.parse(Armory.workshopBag())')
 for row in mapped:assert inventory[row['crafttable_id']]==expected[row['id']]and bag['inventory'][row['id']]==3-expected[row['id']],row
 passed(f'All{len(mapped)}native Armory→Crafttable transfers accept exact1/2/3quantities with identity/ruleset and conservation')
 snapshot=c.eval('JSON.stringify(state)');retry=a.eval('Object.keys(JSON.parse(Armory.workshopBag()).sent).map(id=>Armory.resendWorkshopTransfer(id))');time.sleep(.5)
 assert c.eval('JSON.stringify(state)')==snapshot and c.eval('JSON.parse(Workshop.pendingTransfers()).length')==0
 passed('All outgoing native receipts replay without adding inventory or pending accepted copies')
 # Engine validation and native save use the exact same functions as transferItem;
 # only the modal and button dispatch are omitted from this bulk path.
 return_rows=c.eval('''interopMapped.map((row,i)=>{const qty=1+i%3;const transfer=engine.prepareTransfer(state,row.crafttable_id,qty,'armory','interop:return:'+i);commit(transfer.state);const error=Workshop.sendItem(JSON.stringify(transfer.envelope));return {id:row.id,quantity:qty,receipt:transfer.envelope.id,error};})''')
 assert all(not r['error']for r in return_rows),return_rows
 q.wait_for(a,'JSON.parse(Armory.workshopPending()).length==='+str(len(mapped)))
 accepted_back=a.eval('JSON.parse(Armory.workshopPending()).map(r=>({id:r.catalog_item_id,receipt:r.id,error:Armory.acceptWorkshopTransfer(r.id)}))')
 assert all(not r['error']for r in accepted_back),accepted_back
 bag=a.eval('JSON.parse(Armory.workshopBag())');inventory=c.eval('state.inventory')
 for row in mapped:assert bag['inventory'][row['id']]==3 and inventory.get(row['crafttable_id'],0)==0,row
 assert a.eval('JSON.parse(Armory.workshopPending()).length')==0
 passed('All144reverse native transfers restore exactly the original Armory quantities and leave Crafttable at zero')
 bag_before=a.eval('Armory.workshopBag()');duplicate=a.eval('Object.keys(JSON.parse(Armory.workshopBag()).accepted).map(id=>({id,error:Armory.acceptWorkshopTransfer(id)}))')
 assert all('already accepted'in r['error']for r in duplicate)and a.eval('Armory.workshopBag()')==bag_before
 passed('Repeated native acceptance rejects all144receipts without changing saved bag')
 workshop=c.eval('JSON.stringify(state)');q.shell('shell','am','force-stop','org.kahns.crafttable');q.shell('shell','am','force-stop','org.completeguide.armory');q.launch('org.kahns.crafttable');c=q.attach('org.kahns.crafttable','https://crafttable.local/');q.launch('org.completeguide.armory');a=q.attach('org.completeguide.armory','https://armory.local/')
 assert c.eval('JSON.stringify(state)')==workshop and a.eval('Armory.workshopBag()')==bag_before
 passed('Both inventories,288transport receipts and history survive process death byte-for-byte')
 results={'sample_count':len(rows),'mapped_count':len(mapped),'unsupported_count':len(unsupported),'passed':len(checks),'checks':checks,'method':'Real Java bridges/intents/persistence; bulk matrix omits UI/native confirmations. Separate representative UI evidence covers controls.','artifacts':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest()for f in [ROOT/'outputs/kahns-crafttable-debug.apk',ROOT/'outputs/arms-and-equipment-guide-debug.apk']},'transfers_out':sends,'transfers_back':return_rows,'save_size':len(workshop)}
 (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
finally:
 for socket in q.sockets:
  try:socket.close()
  except Exception:pass
 for port in q.ports:q.subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],capture_output=True)
