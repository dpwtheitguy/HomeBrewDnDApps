#!/usr/bin/env python3
"""Simulate process death between accepted inventory save and transport ack."""
import importlib.util
import json
from pathlib import Path
import time
spec=importlib.util.spec_from_file_location('craftqa',Path(__file__).with_name('v2_android_acceptance.py'))
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)
try:
    qa.launch('org.completeguide.armory');arm=qa.attach('org.completeguide.armory','https://armory.local/')
    item='bg3-wiki:3767'
    result=arm.eval('Armory.setWorkshopQuantity('+json.dumps(item)+',1)')
    assert not result,result
    qa.launch('org.kahns.crafttable');dev=qa.attach('org.kahns.crafttable','https://crafttable.local/')
    prior_ids=dev.eval('JSON.parse(Workshop.pendingTransfers()).map(row=>row.id)')
    qa.launch('org.completeguide.armory')
    result=arm.eval('Armory.sendWorkshopItem('+json.dumps(item)+',1)')
    assert not result,result
    dev=qa.attach('org.kahns.crafttable','https://crafttable.local/')
    dev.eval('new Promise(r=>setTimeout(r,400))')
    incoming=dev.eval('JSON.parse(Workshop.pendingTransfers())')
    fresh=[row for row in incoming if row['id']not in prior_ids];assert len(fresh)==1,incoming
    receipt=fresh[0]
    before=dev.eval('state.inventory["bg3:healing"]||0')
    # Persist acceptance but deliberately omit native acknowledgement.
    dev.eval('commit(engine.receiveTransfer(state,JSON.parse(Workshop.pendingTransfers()).find(row=>row.id==='+json.dumps(receipt['id'])+')));true')
    assert dev.eval('state.inventory["bg3:healing"]')==before+1
    qa.shell('shell','am','force-stop','org.kahns.crafttable');qa.launch('org.kahns.crafttable')
    dev=qa.attach('org.kahns.crafttable','https://crafttable.local/')
    dev.eval('new Promise(r=>setTimeout(r,400))')
    assert dev.eval('JSON.parse(Workshop.pendingTransfers()).some(row=>row.id==='+json.dumps(receipt['id'])+')')
    qa.confirmed(dev,qa.click('Accept transfer','Array.from(byId("incoming-transfers").querySelectorAll("[data-receipt-id]")).find(row=>row.dataset.receiptId==='+json.dumps(receipt['id'])+')'))
    assert dev.eval('state.inventory["bg3:healing"]')==before+1
    assert dev.eval('JSON.parse(Workshop.pendingTransfers()).map(row=>row.id)')==prior_ids
    result='Native inbox recovers after process death between inventory commit and acknowledgement, without a duplicate award.'
    report=qa.OUT/'results.json';data=json.loads(report.read_text())
    if result not in data['checks']:data['checks'].append(result);data['passed']=len(data['checks'])
    report.write_text(json.dumps(data,indent=2)+'\n');print('PASS '+result)
finally:
    for socket in qa.sockets:
        try:socket.close()
        except Exception:pass
    for port in qa.ports:
        qa.subprocess.run([*qa.ADB,'forward','--remove','tcp:'+port],capture_output=True)
