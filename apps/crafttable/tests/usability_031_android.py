#!/usr/bin/env python3
"""All filter, standard prices and linked ingredient cards on real Android."""
import importlib.util,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('craftqa',Path(__file__).with_name('v2_android_acceptance.py'));q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
q.OUT=Path(q.os.environ.get('CRAFTTABLE_QA_OUTPUT',str(q.OUT)));q.OUT.mkdir(exist_ok=True,parents=True)
checks=[]
try:
 q.shell('install','-r',str(ROOT/'outputs/kahns-crafttable-debug.apk'));q.shell('install','-r',str(ROOT/'outputs/arms-and-equipment-guide-debug.apk'));q.launch('org.kahns.crafttable')
 d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,500))')
 d.eval('commit(engine.fresh());clearRecipeFilters();showView("recipes");true')
 assert d.eval('byId("mode").value')=='all'
 assert d.eval('document.querySelectorAll("#recipe-grid [data-recipe-id]").length')==len(q.PACK['recipes'])
 d.eval('showView("supplies");true');assert d.eval('byId("supply-grid").children.length')==len(q.PACK['items'])
 assert d.eval('byId("supply-grid").textContent.includes("BG3")&&byId("supply-grid").textContent.includes("D&D 2024")')
 checks.append('All defaults to both libraries, with all installed recipes and supplies and distinct rule labels.')
 d.eval('openRecipe("recipe:brew-greater-healing",3);true')
 link='Array.from(byId("detail-body").querySelectorAll(".item-link")).find(a=>a.textContent==="Ashes of Balsam")'
 d.eval(link+'.click();true')
 assert d.eval('byId("detail-body").querySelector("h2").textContent')=='Ashes of Balsam'
 assert 'extract'in d.eval('byId("detail-body").textContent').lower()
 q.capture(d,'ashes-of-balsam-tablet.png')
 d.eval(q.click('Back to recipe','byId("detail-body")'))
 assert d.eval('selectedRecipe')=='recipe:brew-greater-healing' and d.eval('byId("recipe-batches").value')=='3'
 assert d.eval('state.mode')=='all'
 checks.append('Ashes of Balsam opens its card and returns to Greater Healing with three batches and All still selected.')
 d.eval('Array.from(byId("detail-body").querySelectorAll(".item-link")).find(a=>a.textContent==="any salt").click();true')
 assert d.eval('byId("detail-body").querySelectorAll(".item-link").length')>=2
 d.eval('byId("detail-body").querySelector(".item-link").click();true')
 assert d.eval('byId("detail-body").querySelector("h2").textContent').startswith('Salts of')
 d.eval(q.click('Back to recipe','byId("detail-body")'))
 # Missing raw supplies also open their actual cards.
 d.eval('Array.from(byId("detail-body").querySelectorAll(".item-link")).find(a=>a.textContent==="Balsam").click();true')
 assert d.eval('byId("detail-body").querySelector("h2").textContent')=='Balsam'
 d.eval('inspectItem(engine.items.get("supplies:herbal"));true')
 assert d.eval('byId("detail-body").textContent.includes("Quantity unit")')
 assert 'not installed'not in d.eval('byId("detail-body").textContent')
 checks.append('Wildcard families, missing raw supplies and generic materials all have usable linked drilldowns.')
 d.eval('closeDetail();commit(engine.setSettings(state,{gold_cp:1000000,mode:"all"}));showView("shops");clearShopLocation();byId("shopping-only").checked=false;byId("shop-search").value="Herbal brewing";renderShops();true')
 offers=d.eval('offersFor("supplies:herbal").map(o=>({shop:o.shop.id,price:o.price}))')
 assert len(offers)>1 and all(row['price']==100 for row in offers)
 d.eval('addBasket('+json.dumps(offers[0]['shop'])+',"supplies:herbal",2);addBasket('+json.dumps(offers[1]['shop'])+',"supplies:herbal",2);true')
 assert d.eval('engine.quoteBasket(state,state.basket,today()).total_cp')==400
 before=d.eval('state.gold_cp');q.confirmed(d,'byId("checkout").click();true')
 assert d.eval('state.gold_cp')==before-400 and d.eval('state.inventory["supplies:herbal"]')==4
 q.capture(d,'standard-prices-tablet.png')
 checks.append('Every herbal-material shop quotes1gp; a four-unit two-merchant basket debits exactly4gp with no markup.')
 # Inspecting either recipe from All does not narrow the library or blend inputs.
 d.eval('openRecipe("recipe:brew-srd-healing");true');assert d.eval('state.mode')=='all'
 d.eval('let pure=engine.fresh();pure.inventory["bg3:healing"]=30;pure.requirements=["Herbalism Kit"];window.crossmode=engine.plan("recipe:brew-srd-healing",pure).ready;true')
 assert d.eval('window.crossmode')is False
 checks.append('All is a display filter; BG3 outputs remain invalid substitutes for tabletop materials.')
 # Real phone-sized viewport checks (API29 only; not iOS or physical-device certification).
 for width in [320,360]:
  q.shell('shell','wm','density','160');q.shell('shell','wm','size',str(width)+'x740');time.sleep(.4)
  d=q.attach('org.kahns.crafttable','https://crafttable.local/');d.eval('new Promise(r=>setTimeout(r,400));closeDetail();showView("recipes");true');q.paint(d)
  assert d.eval('document.documentElement.scrollWidth<=innerWidth'),('workbench',width)
  q.capture(d,'all-phone-'+str(width)+'.png')
  d.eval('openRecipe("recipe:brew-greater-healing",3);true');q.paint(d)
  assert d.eval('document.documentElement.scrollWidth<=innerWidth&&byId("detail-backdrop").scrollWidth<=innerWidth'),('recipe',width)
  q.capture(d,'ingredient-links-phone-'+str(width)+'.png')
  for view in ['shops','supplies','settings']:
   d.eval('closeDetail();showView('+json.dumps(view)+');true');q.paint(d)
   assert d.eval('document.documentElement.scrollWidth<=innerWidth'),(view,width)
 checks.append('Workbench, ingredients, shops, supplies and setup fit320px and360px phone widths without horizontal overflow.')
 # Universal prices also apply in the exchange-enabled Armory companion.
 q.launch('org.completeguide.armory');a=q.attach('org.completeguide.armory','https://armory.local/');a.eval('new Promise(r=>setTimeout(r,400));true')
 a.eval('standardMerchantPricesReady')
 prices=a.eval('Object.values(merchantShops).map(shop=>merchantPrice(shop,"dagger",JSON.parse(Armory.item("open5e-srd-2024:srd-2024_dagger"))))')
 assert len(set(prices))==1 and prices[0]==200,prices
 checks.append('All six Armory companion merchants use the same2gp Dagger price, including formerly marked-up stores.')
 (q.OUT/'results.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'platform':'Android10/API29','viewports':['320x740@160dpi','360x740@160dpi','1280x800']},indent=2)+'\n')
 print('\n'.join('PASS '+text for text in checks),flush=True)
finally:
 q.shell('shell','wm','size','reset');q.shell('shell','wm','density','reset')
 for sock in q.sockets:
  try:sock.close()
  except Exception:pass
 for port in q.ports:q.subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],capture_output=True)
