#!/usr/bin/env python3
"""Feature-level Android checks on a disposable emulator (never the user's tablet)."""
import concurrent.futures
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.request import urlopen
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('armoryqa',ROOT/'apps/arms-and-equipment/tests/filter_matrix.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)
SERIAL='emulator-5584'; ADB=['adb','-s',SERIAL]
PACK=json.loads((ROOT/'catalog/crafting/crafting.json').read_text())
OUT=Path(os.environ.get('CRAFTTABLE_QA_OUTPUT',str(ROOT/'outputs/crafttable-android-qa')));OUT.mkdir(parents=True,exist_ok=True)
ports=[];sockets=[];checks=[]

def shell(*args):return subprocess.check_output([*ADB,*args],text=True)
def launch(package):shell('shell','am','start','-W','-n',package+'/.MainActivity')
def attach(package,origin,ready_expression=None):
    deadline=time.monotonic()+20
    while True:
        try:
            pid=shell('shell','pidof',package).strip().split()[0]
            port=shell('forward','tcp:0','localabstract:webview_devtools_remote_'+pid).strip();ports.append(port)
            with urlopen('http://127.0.0.1:'+port+'/json',timeout=2)as response:pages=json.load(response)
            page=next(p for p in pages if p['url'].startswith(origin))
            sock=qa.create_connection(page['webSocketDebuggerUrl'],timeout=20,suppress_origin=True);sockets.append(sock)
            dev=qa.DevTools(sock)
            ready=ready_expression or ('typeof Armory!=="undefined"' if 'armory.local' in origin else 'typeof state!=="undefined"&&state')
            if not dev.eval('document.readyState==="complete"&&('+ready+')'):raise RuntimeError('WebView still loading')
            time.sleep(.3)
            dev.eval('document.readyState') # Detect a replaced startup execution context before handing it off.
            return dev
        except Exception:
            if time.monotonic()>deadline:raise
            time.sleep(.2)

def wait_for(dev,expression):
    return dev.eval('new Promise((resolve,reject)=>{let n=0;const timer=setInterval(()=>{try{if('+expression+'){clearInterval(timer);resolve(true);return;}}catch(error){}if(n++>200){clearInterval(timer);reject(Error("UI condition timed out"));}},50)})')

def paint(dev):dev.eval('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');time.sleep(.3)
def capture(dev,name):
    dev.eval('byId("notice").textContent="";true');paint(dev);(OUT/name).write_bytes(subprocess.check_output([*ADB,'exec-out','screencap','-p']))
def click(text,root='document'):
    return "Array.from("+root+".querySelectorAll('button')).find(b=>b.textContent.trim()==="+json.dumps(text)+").click();true"
def confirmed(dev,expression,accept=True):
    # Exercise the real WebChromeClient dialog, not a stubbed window.confirm.
    with concurrent.futures.ThreadPoolExecutor(max_workers=1)as executor:
        future=executor.submit(dev.eval,expression)
        deadline=time.monotonic()+12
        while True:
            shell('shell','uiautomator','dump','/sdcard/crafttable-window.xml')
            xml=shell('shell','cat','/sdcard/crafttable-window.xml')
            nodes=ET.fromstring(xml).iter('node')
            target=next((n for n in nodes if n.attrib.get('resource-id')=='android:id/button'+('1'if accept else'2')),None)
            if target is not None:
                x1,y1,x2,y2=map(int,re.findall(r'\d+',target.attrib['bounds']))
                shell('shell','input','tap',str((x1+x2)//2),str((y1+y2)//2));break
            if future.done():raise AssertionError('Expected a native confirmation dialog: '+str(future.result()))
            if time.monotonic()>deadline:raise AssertionError('Native confirmation did not appear')
        return future.result(timeout=10)

def native_confirmed(dev,expression,accept=True):
    # Java bridge controllers post dialogs asynchronously and return immediately.
    # Unlike blocking JavaScript confirm(), completion is not proof of a missing dialog.
    result=dev.eval(expression);deadline=time.monotonic()+12
    while True:
        shell('shell','uiautomator','dump','/sdcard/crafttable-window.xml')
        nodes=ET.fromstring(shell('shell','cat','/sdcard/crafttable-window.xml')).iter('node')
        target=next((n for n in nodes if n.attrib.get('resource-id')=='android:id/button'+('1'if accept else'2')),None)
        if target is not None:
            x1,y1,x2,y2=map(int,re.findall(r'\d+',target.attrib['bounds']))
            shell('shell','input','tap',str((x1+x2)//2),str((y1+y2)//2));return result
        if time.monotonic()>deadline:raise AssertionError('Posted native confirmation did not appear')

def passed(text):checks.append(text);print('PASS '+text,flush=True)
if __name__ == '__main__':
    try:
        shell('install','-r',str(ROOT/'outputs/kahns-crafttable-debug.apk'))
        shell('install','-r',str(ROOT/'outputs/arms-and-equipment-guide-debug.apk'))
        shell('shell','wm','density','213');time.sleep(1)
        launch('org.kahns.crafttable');dev=attach('org.kahns.crafttable','https://crafttable.local/')
        dev.eval('new Promise((r,j)=>{let n=0;const t=setInterval(()=>{if(typeof state!=="undefined"&&state&&typeof details!=="undefined"){clearInterval(t);r(true)}else if(n++>150){clearInterval(t);j(Error(document.body.innerText))}},50)})')
        dev.eval('commit(engine.fresh());true')
        assert dev.eval('data.recipes.length')==len(PACK['recipes'])
        assert dev.eval('Object.keys(details).length')==len({i['catalog_item_id'] or i['id'] for i in PACK['items'] if i['catalog_item_id'] or i.get('offline_card')})
        dev.eval('commit(engine.setSettings(state,{mode:"dnd-2024"}));byId("tool-filter").value="Smith’s Tools";renderRecipes();true')
        assert dev.eval('byId("recipe-grid").children.length')>10
        dev.eval('clearRecipeFilters();commit(engine.setSettings(state,{mode:"bg3"}));showView("supplies");byId("sample").click();showView("recipes");byId("search").value="Rogue\'s Morsel";renderRecipes();true')
        assert dev.eval('byId("recipe-grid").textContent.includes("Brew Potion of Healing")')
        passed(str(len(PACK['recipes']))+' recipes, offline item cards, tool filtering and recursive ingredient discovery render on Android.')
        dev.eval('showView("settings");byId("gold").value="100";byId("gold").dispatchEvent(new Event("input"));window.realWorkshop=Workshop;window.Workshop={save:function(){return "Storage is full. Your change was not saved."}};byId("save-settings").click();true')
        assert dev.eval('state.gold_cp')==0
        dev.eval('showView("recipes");showView("settings");true')
        assert dev.eval('byId("gold").value')=='100'
        dev.eval('window.Workshop=window.realWorkshop;byId("save-settings").click();true')
        assert dev.eval('state.gold_cp')==10000
        passed('Failed native save retains setup draft across navigation and a later retry saves it.')
        dev.eval('showView("settings");byId("gold").value="100";byId("gold").dispatchEvent(new Event("input"));byId("persuasion").value="2";byId("persuasion").dispatchEvent(new Event("input"));byId("requirements").querySelector("input").click();true')
        assert dev.eval('byId("gold").value')=='100'
        dev.eval('byId("save-settings").click();clearRecipeFilters();openRecipe("recipe:brew-healing",2);'+click('Save crafting plan','byId("detail-body")'))
        dev.eval('openRecipe("recipe:brew-antidote",1);'+click('Save crafting plan','byId("detail-body")'))
        assert dev.eval('state.plans.length')==2
        assert dev.eval('Object.keys(engine.planAll(state).missing).length')>0
        assert dev.eval('engine.planAll(state).rows[1].ready')is False
        capture(dev,'plans-landscape.png')
        dev.eval('byId("plan-grid").scrollIntoView();true');capture(dev,'plan-controls-landscape.png')
        dev.eval('byId("gathering-list").scrollIntoView();true');capture(dev,'gathering-landscape.png')
        passed('Saved goals allocate owned ingredients once, preserve workshop drafts and show a combined shortage list.')
        dev.eval('byId("plans-shop").click();byId("fill-basket").click();true')
        assert dev.eval('state.basket.length')>0
        dev.eval('byId("basket").scrollIntoView();true');capture(dev,'basket-landscape.png')
        dev.eval('byId("shop-grid").scrollIntoView();true');capture(dev,'offers-landscape.png')
        before_gold=dev.eval('state.gold_cp');quote=dev.eval('engine.quoteBasket(state,state.basket,today()).total_cp')
        confirmed(dev,'byId("checkout").click();true')
        assert dev.eval('state.gold_cp')==before_gold-quote
        assert dev.eval('state.basket.length')==0
        assert dev.eval('Object.keys(engine.planAll(state).missing).length')==0
        capture(dev,'shops-landscape.png')
        passed('Basket-from-list checkout debits the quoted merchant total atomically and clears planned shortages.')
        dev.eval('showView("plans");true')
        confirmed(dev,click('Start plan','byId("plan-grid").firstElementChild'))
        assert dev.eval('state.inventory["bg3:healing"]')==2
        confirmed(dev,click('Start plan','byId("plan-grid").firstElementChild'))
        assert dev.eval('state.inventory["bg3:antidote"]')==1
        dev.eval('showView("history");true')
        confirmed(dev,click('Correct this transaction','byId("history-grid")'))
        assert dev.eval('state.inventory["bg3:antidote"]||0')==0
        assert dev.eval('state.inventory["bg3:healing"]')==2
        assert dev.eval('byId("history-grid").querySelectorAll("button").length')==0
        capture(dev,'history-landscape.png')
        # Empty gathering assistance must not erase an unrelated saved basket.
        dev.eval('selectedRecipe="";addBasket("shop:field","bg3:rogues",1);showView("shops");byId("fill-basket").click();true')
        assert dev.eval('state.basket.length')==1
        dev.eval('update(next=>{next.basket=[]});true')
        # A pristine old purse draft must rebase after spending elsewhere.
        dev.eval('showView("settings");showView("shops");commit(engine.purchase(state,"shop:field","bg3:mugwort",1,today()));showView("settings");byId("requirements").querySelector("input").click();true')
        spent=dev.eval('state.gold_cp')
        dev.eval('byId("save-settings").click();true')
        assert dev.eval('state.gold_cp')==spent
        passed('Empty gathering list preserves an existing basket; tool-only setup save cannot restore spent gold.')
        passed('Plans craft through actual controls and the latest safe correction restores resources once.')
        dev.eval('inspectItem(engine.items.get("bg3:healing"));true')
        assert dev.eval('byId("detail-body").innerText.includes("Burning")')
        capture(dev,'inspection-landscape.png')
        passed('Finished-item inspection includes complete mapped potion mechanics beyond its short summary.')
        dev.eval('closeDetail();showView("settings");byId("restore-text").value=JSON.stringify(state);true')
        backup=dev.eval('JSON.stringify(state)')
        confirmed(dev,'byId("restore").click();true',False)
        assert dev.eval('JSON.stringify(state)')==backup
        confirmed(dev,'byId("restore").click();true',True)
        assert dev.eval('state.inventory["bg3:healing"]')==2
        passed('Real Android restore confirmation and cancellation both work.')
        # Full bidirectional companion transfer, explicit accept, and duplicate retry.
        dev.eval('showView("supplies");true')
        confirmed(dev,'transferItem(engine.items.get("bg3:healing"),1);true')
        assert dev.eval('state.inventory["bg3:healing"]')==1
        receipt=dev.eval('state.transfers[state.transfers.length-1].envelope')
        arm=attach('org.completeguide.armory','https://armory.local/')
        paint(arm)
        wait_for(arm,'Array.from(document.querySelectorAll("#workshop-bag [data-receipt-id]")).some(row=>row.dataset.receiptId==='+json.dumps(receipt['id'])+')')
        before_bag=arm.eval('JSON.parse(Armory.workshopBag()).inventory['+json.dumps(receipt['catalog_item_id'])+']||0')
        arm.eval(click('Accept into owned bag','Array.from(document.querySelectorAll("#workshop-bag [data-receipt-id]")).find(row=>row.dataset.receiptId==='+json.dumps(receipt['id'])+')'))
        catalogid=receipt['catalog_item_id']
        assert arm.eval('JSON.parse(Armory.workshopBag()).inventory['+json.dumps(catalogid)+']')==before_bag+1
        launch('org.kahns.crafttable')
        dev.eval('Workshop.sendItem('+json.dumps(json.dumps(receipt))+');true')
        time.sleep(.3)
        assert arm.eval('JSON.parse(Armory.workshopBag()).inventory['+json.dumps(catalogid)+']')==before_bag+1
        assert arm.eval('JSON.parse(Armory.workshopPending()).some(row=>row.id==='+json.dumps(receipt['id'])+')')is False
        arm.eval('document.getElementById("open-workshop-bag").click();true')
        pending_before=dev.eval('JSON.parse(Workshop.pendingTransfers()).map(row=>row.id)')
        confirmed(arm,click('Send to Crafttable','Array.from(document.querySelectorAll("#workshop-bag [data-catalog-id]")).find(row=>row.dataset.catalogId==='+json.dumps(catalogid)+')'))
        paint(dev)
        incoming=dev.eval('JSON.parse(Workshop.pendingTransfers())')
        received=next(row for row in incoming if row['id']not in pending_before)
        wait_for(dev,'Array.from(document.querySelectorAll("#incoming-transfers [data-receipt-id]")).some(row=>row.dataset.receiptId==='+json.dumps(received['id'])+')')
        confirmed(dev,click('Accept transfer','Array.from(document.querySelectorAll("#incoming-transfers [data-receipt-id]")).find(row=>row.dataset.receiptId==='+json.dumps(received['id'])+')'))
        assert dev.eval('state.inventory["bg3:healing"]')==2
        launch('org.completeguide.armory');arm=attach('org.completeguide.armory','https://armory.local/')
        assert arm.eval('JSON.parse(Armory.workshopBag()).inventory['+json.dumps(catalogid)+']')==before_bag
        launch('org.kahns.crafttable');dev=attach('org.kahns.crafttable','https://crafttable.local/')
        passed('Bidirectional item exchange conserves quantities and duplicate receipt retry grants nothing extra.')
        dev.eval('showView("history");byId("transfer-outbox").scrollIntoView();true');capture(dev,'receipts-landscape.png')
        dev.eval('inspectItem(engine.items.get("bg3:healing"));true')
        dev.eval(click('Open in Arms and Equipment','byId("detail-body")'))
        time.sleep(.5)
        assert arm.eval('selected')==catalogid
        passed('Full-item handoff opens the exact stable-ID item in Arms and Equipment.')
        launch('org.kahns.crafttable');dev=attach('org.kahns.crafttable','https://crafttable.local/')
        shell('shell','am','start','-W','-a','android.intent.action.VIEW','-d','crafttable://recipe/recipe:brew-antidote','-n','org.kahns.crafttable/.MainActivity')
        time.sleep(.2)
        assert dev.eval('selectedRecipe')=='recipe:brew-antidote'
        shell('shell','am','start','-W','-a','android.intent.action.VIEW','-d','crafttable://recipe/recipe:brew-healing','-n','org.kahns.crafttable/.MainActivity')
        time.sleep(.2)
        assert dev.eval('selectedRecipe')=='recipe:brew-healing'
        passed('Warm recipe links open two distinct targets in the existing app instance.')
        launch('org.kahns.crafttable');dev.eval('closeDetail();showView("plans");true')
        before=dev.eval('JSON.stringify(state)')
        shell('install','-r',str(ROOT/'outputs/kahns-crafttable-debug.apk'))
        shell('shell','am','force-stop','org.kahns.crafttable');launch('org.kahns.crafttable')
        dev=attach('org.kahns.crafttable','https://crafttable.local/')
        dev.eval('new Promise(r=>setTimeout(r,600))')
        assert dev.eval('JSON.stringify(state)')==before
        passed('Plans, receipts, purse, inventory and history survive APK update and process restart.')
        dev.eval('showView("plans");true');capture(dev,'plans-final-landscape.png')
        shell('shell','wm','size','800x1280');time.sleep(.5)
        dev.eval('showView("recipes");true');paint(dev)
        assert dev.eval('document.documentElement.scrollWidth<=innerWidth')
        capture(dev,'workbench-portrait.png')
        for view in ['plans','shops','history','settings']:
            dev.eval('showView('+json.dumps(view)+');true');paint(dev)
            assert dev.eval('document.documentElement.scrollWidth<=innerWidth'),view
        passed('Workbench, plans, shops, history and setup fit the compact tablet viewport without horizontal overflow.')
        dev.eval('inspectItem(data.items.find(item=>item.catalog_item_id==="open5e-srd-2024:srd-2024_plate-armor"));true')
        assert dev.eval('document.documentElement.scrollWidth<=innerWidth')
        capture(dev,'plate-inspection-portrait.png')
        (OUT/'results.json').write_text(json.dumps({'passed':len(checks),'checks':checks},indent=2)+'\n')
    finally:
        shell('shell','wm','size','reset');shell('shell','wm','density','reset')
        for sock in sockets:
            try:sock.close()
            except Exception:pass
        for port in ports:
            subprocess.run([*ADB,'forward','--remove','tcp:'+port],capture_output=True)
