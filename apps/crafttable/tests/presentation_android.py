#!/usr/bin/env python3
"""Verify documentation stays on cards while credits are centralized."""
import importlib.util,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('craftqa',Path(__file__).with_name('v2_android_acceptance.py'));q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
checks=[]
try:
    q.shell('install','-r',str(ROOT/'outputs/kahns-crafttable-debug.apk'));q.launch('org.kahns.crafttable')
    d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,500))')
    before=d.eval('JSON.stringify(state.inventory)')
    d.eval('inspectItem(data.items.find(i=>i.catalog_item_id==="open5e-srd-2024:srd-2024_plate-armor"));true')
    text=d.eval('byId("detail-body").innerText')
    assert 'Armor Class: 18'in text and 'Strength requirement: 15'in text
    assert 'Creative Commons'not in text and '\nAttribution\n'not in text
    assert d.eval('byId("detail-body").querySelectorAll(".source-link").length')>=2
    d.eval('byId("detail-backdrop").scrollTop=byId("detail-backdrop").scrollHeight;true');q.capture(d,'item-documentation-without-license-landscape.png')
    checks.append('Item gameplay rules and clickable documentation remain, without repeated licensing sections.')
    d.eval('closeDetail();showView("settings");true')
    assert d.eval('byId("about-credits").open')is False
    d.eval('byId("about-credits").querySelector("summary").click();byId("about-credits").scrollIntoView();true')
    about=d.eval('byId("about-credits").innerText')
    assert 'Wizards of the Coast'in about and 'Creative Commons Attribution 4.0'in about
    assert 'Game-icons.net'in about
    q.capture(d,'about-credits-landscape.png')
    checks.append('About & Credits is collapsed by default and retains rules and artwork attribution in one place.')
    q.shell('shell','wm','density','213');q.shell('shell','wm','size','800x1280');time.sleep(.5)
    d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,400));showView("settings");byId("about-credits").open=true;byId("about-credits").scrollIntoView();true');q.paint(d)
    assert d.eval('document.documentElement.scrollWidth<=innerWidth')
    assert d.eval('JSON.stringify(state.inventory)')==before
    q.capture(d,'about-credits-portrait.png')
    checks.append('Centralized credits fit the compact tablet layout; the presentation update preserves inventory.')
    (q.OUT/'presentation-results.json').write_text(json.dumps({'passed':len(checks),'checks':checks},indent=2)+'\n')
    print('\n'.join('PASS '+s for s in checks),flush=True)
finally:
    q.shell('shell','wm','size','reset');q.shell('shell','wm','density','reset')
    for sock in q.sockets:
        try:sock.close()
        except Exception:pass
    for port in q.ports:q.subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],capture_output=True)
