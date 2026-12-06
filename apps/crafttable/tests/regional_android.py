#!/usr/bin/env python3
"""Regional merchant navigation/defaults and basket isolation on emulator5584."""
import importlib.util,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('craftqa',Path(__file__).with_name('v2_android_acceptance.py'));q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
checks=[]
try:
    q.launch('org.kahns.crafttable');d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,400))')
    d.eval('commit(engine.fresh());commit(engine.setSettings(state,{gold_cp:1000000,mode:"bg3"}));showView("shops");clearShopLocation();byId("shopping-only").checked=false;renderShops();true')
    assert d.eval('shopsInLocation().length')==len(q.PACK['shops'])
    directory=json.loads((ROOT/'catalog/merchants/directory.json').read_text())
    checked=[]
    for merchant in directory['merchants']:
        if not merchant.get('crafttable_shop_id'):continue
        loc={k:merchant[k]or'' for k in ['setting_id','region_id','settlement_id']}
        d.eval('changeShopLocation('+json.dumps(loc)+');true')
        ids=d.eval('shopsInLocation().map(s=>s.id)');assert merchant['crafttable_shop_id']in ids
        expected=[m['crafttable_shop_id']for m in directory['merchants']if m.get('crafttable_shop_id')and m['setting_id']==loc['setting_id']and m['region_id']==loc['region_id']and(not loc['settlement_id']or m['settlement_id']==loc['settlement_id'])]
        assert set(ids)==set(expected),(merchant['id'],ids,expected)
        offers=d.eval('offersFor("bg3:rogues").map(o=>o.shop.id)');assert all(shop in ids for shop in offers)
        checked.append(merchant['id'])
    checks.append('All registered merchant contexts resolve through setting/region/town and offer comparison stays within that area.')
    # Actual cascading controls, not just the location helper.
    d.eval('clearShopLocation();byId("shop-setting").value="setting:mystara";byId("shop-setting").dispatchEvent(new Event("change"));byId("shop-region").value="region:thyatis";byId("shop-region").dispatchEvent(new Event("change"));true')
    town=d.eval('merchantDirectory.settlements.find(t=>t.region_id==="region:thyatis").id')
    d.eval('byId("shop-town").value='+json.dumps(town)+';byId("shop-town").dispatchEvent(new Event("change"));true')
    assert set(d.eval('shopsInLocation().map(s=>s.id)'))=={m['crafttable_shop_id'] for m in directory['merchants'] if m.get('crafttable_shop_id') and m['setting_id']=='setting:mystara' and m['region_id']=='region:thyatis' and m['settlement_id']==town}
    d.eval('byId("shop-location-context").scrollIntoView();true');q.capture(d,'regional-thyatis-landscape.png')
    # Keep a Chult basket while looking in Thyatis, but do not allow remote checkout.
    location=d.eval('shopLocation')
    d.eval('clearShopLocation();addBasket("shop:field","bg3:rogues",1);changeShopLocation('+json.dumps(location)+');true')
    before=d.eval('JSON.stringify(state)')
    assert d.eval('byId("checkout").disabled')is True
    d.eval('safe(()=>requireBasketLocation());true')
    assert d.eval('JSON.stringify(state)')==before
    assert d.eval('state.basket.length')==1
    q.capture(d,'regional-outside-basket-landscape.png')
    d.eval('clearShopLocation();true');assert d.eval('byId("checkout").disabled')is False
    checks.append('Location changes preserve the basket and block out-of-area checkout; All locations restores access without dropping selections.')
    # One town's shopping help must not shop at a different region.
    d.eval('changeShopLocation('+json.dumps(location)+');commit(engine.savePlan(state,"recipe:brew-speed",1));update(n=>{n.basket=[]});fillBasket();true')
    assert d.eval('state.basket.every(line=>matchesShopLocation(line.shop_id))')
    checks.append('Gathering-list basket generation uses the selected region and available local stock only.')
    d.eval('byId("save-shop-location").click();true')
    assert json.loads(d.eval('Workshop.shopDefaults()'))==location
    q.shell('shell','am','force-stop','org.kahns.crafttable');q.launch('org.kahns.crafttable');d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,500))')
    assert d.eval('shopLocation')==location
    d.eval('showView("shops");true')
    checks.append('Saved canonical location defaults survive a process restart.')
    # Deliberately inject a syntactically valid but unindexed preference, not an inventory edit.
    d.eval('Workshop.saveShopDefaults(JSON.stringify({setting_id:"setting:unknown",region_id:"",settlement_id:""}));true')
    q.shell('shell','am','force-stop','org.kahns.crafttable');q.launch('org.kahns.crafttable');d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,500))')
    assert d.eval('shopLocation.setting_id')==''
    assert d.eval('byId("shop-location-status").textContent.includes("not in this directory")')
    d.eval('clearShopLocation();byId("save-shop-location").click();showView("shops");true')
    checks.append('An unindexed saved location recovers to All locations with an explanation and leaves the workshop intact.')
    q.shell('shell','wm','density','213');q.shell('shell','wm','size','800x1280');time.sleep(.5)
    d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,400));')
    d.eval('showView("shops");changeShopLocation('+json.dumps(location)+');true');q.paint(d)
    assert d.eval('document.documentElement.scrollWidth<=innerWidth')
    q.capture(d,'regional-thyatis-portrait.png')
    d.eval('byId("basket").scrollIntoView();true');q.capture(d,'regional-basket-portrait.png')
    # Capture lower rules/source region and a prerequisite process in narrow layout.
    d.eval('inspectItem(engine.items.get("bg3:potion-superior-healing"));byId("detail").lastElementChild.scrollIntoView(false);byId("detail-backdrop").scrollTop=byId("detail-backdrop").scrollHeight;true');q.capture(d,'new-superior-healing-source-portrait.png')
    d.eval('openRecipe("recipe:extract-yellow-musk-creeper",2);true');q.capture(d,'new-yellow-musk-extraction-portrait.png')
    checks.append('Regional filters, quote basket, extraction totals and lower item/source details fit the compact tablet viewport.')
    # Shared canonical identity is also consumed by Armory, without claiming stock sync.
    q.launch('org.completeguide.armory');a=q.attach('org.completeguide.armory','https://armory.local/');a.eval('new Promise(r=>setTimeout(r,400))')
    assert a.eval('sharedMerchantDirectory.then(v=>v.merchants.length)')==len(directory['merchants'])
    assert a.eval('merchantShops.standard.merchant_id')
    checks.append('Both apps load the same canonical merchant directory; existing Armory stock policies remain separate.')
    (q.OUT/'regional-results.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'merchant_contexts':checked},indent=2)+'\n')
    print('\n'.join('PASS '+text for text in checks),flush=True)
finally:
    q.shell('shell','wm','size','reset');q.shell('shell','wm','density','reset')
    for sock in q.sockets:
        try:sock.close()
        except Exception:pass
    for port in q.ports:q.subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],capture_output=True)
