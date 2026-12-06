#!/usr/bin/env python3
"""Special-gear Android regression on disposable emulator-5584 only.

Exercises seven crafting routes, inline inspection, native confirmations, shops,
lifecycle and compact/enlarged layouts. Restores workshop content (with normal
revision advancement) and display settings. Never target a user device.
"""
from pathlib import Path
import importlib.util,json,subprocess,time,hashlib
ROOT=Path(__file__).resolve().parents[3]
PACK=json.loads((ROOT/'catalog/crafting/crafting.json').read_text())
s=importlib.util.spec_from_file_location('q',ROOT/'apps/crafttable/tests/v2_android_acceptance.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
q.OUT=Path(q.os.environ.get('CRAFTTABLE_QA_OUTPUT',str(q.OUT)));q.OUT.mkdir(parents=True,exist_ok=True)
checks=[];devices=[];saved_fixture=None;runtime_version=None
def display_override(kind):
 return next((line.split(': ',1)[1] for line in q.shell('shell','wm',kind).splitlines() if line.startswith('Override ')),None)
old_size,old_density=display_override('size'),display_override('density')
old_font=q.shell('shell','settings','get','system','font_scale').strip()
def passed(s):checks.append(s);(q.OUT/'partial-checks.json').write_text(json.dumps(checks,indent=2));print('PASS '+s,flush=True)
def connect():
 q.launch('org.kahns.crafttable');time.sleep(.8)
 for attempt in range(5):
  try:
   d=q.attach('org.kahns.crafttable','https://crafttable.local/');q.wait_for(d,'typeof state!=="undefined"&&state&&typeof details!=="undefined"');q.paint(d);return d
  except AssertionError:
   if attempt==4:raise
   time.sleep(.3)
try:
 dev=connect();saved_fixture=dev.eval('JSON.stringify(state)');runtime_version=dev.eval('byId("app-version").textContent')
 assert dev.eval('data.recipes.length')==len(PACK['recipes'])
 assert dev.eval('Object.keys(details).length')==len({i['catalog_item_id'] or i['id'] for i in PACK['items'] if i['catalog_item_id'] or i.get('offline_card')})
 for slug in ['eyepatch','samurai-armor','katana','crossbow-grappling-launcher','boomerang','grappling-hook','rope']:
  rid='recipe:make-'+slug
  dev.eval('closeDetail();commit(engine.fresh());clearRecipeFilters();showView("recipes");byId("search").value='+json.dumps(slug.replace('-',' '))+';renderRecipes();true')
  # Exact recipe is discoverable by its displayed name; punctuation is not an alias promise.
  name=dev.eval('engine.recipes.get('+json.dumps(rid)+').name')
  dev.eval('byId("search").value='+json.dumps(name.replace('Craft ',''))+';renderRecipes();true')
  assert dev.eval('byId("recipe-grid").textContent.includes('+json.dumps(name)+')'),slug
  dev.eval('(()=>{const r=engine.recipes.get('+json.dumps(rid)+');const s=engine.fresh();s.inventory=Object.fromEntries(r.inputs.map(i=>[i.item_id,i.quantity]));s.requirements=r.requirements.slice();commit(s);openRecipe(r.id);})();true')
  gated=dev.eval('engine.recipes.get('+json.dumps(rid)+').physical_materials_required')
  if gated:
   assert dev.eval('byId("craft-now").disabled'),slug
   dev.eval('byId("physical-materials").click();true')
  assert not dev.eval('byId("craft-now").disabled'),slug
  dev.eval(q.click('Inspect finished item','byId("detail-body")'))
  text=dev.eval('byId("detail-body").textContent')
  if slug not in ['rope','grappling-hook']:
   assert 'local Crafttable definition' in text and 'cannot be transferred' in text,slug
   assert not dev.eval('Array.from(byId("detail-body").querySelectorAll("button")).some(b=>b.textContent.includes("Open in Arms"))')
  assert 'Full offline rules are not installed' not in text
  dev.eval(q.click('Back to recipe','byId("detail-body")'))
  before=dev.eval('JSON.stringify(state)');q.confirmed(dev,'byId("craft-now").click();true',False);assert dev.eval('JSON.stringify(state)')==before
  q.confirmed(dev,'byId("craft-now").click();true')
  assert dev.eval('state.projects.length')==1
  out=dev.eval('state.projects[0].outputs[0].item_id');assert dev.eval('state.inventory['+json.dumps(out)+']||0')==0
  total=dev.eval('state.projects[0].total_hours')
  dev.eval('showView("projects");byId("project-grid").querySelector(".work-hours input").value='+str(total)+';'+q.click('Log hours','byId("project-grid")'))
  assert dev.eval('state.inventory['+json.dumps(out)+']')==1
  assert not dev.eval('byId("project-grid").querySelector(".work-hours")!==null')
  dev.eval('showView("supplies");byId("supply-search").value='+json.dumps(name.replace('Craft ',''))+';renderSupplies();true')
  assert dev.eval('byId("supply-grid").children.length')==1,slug
  if slug not in ['rope','grappling-hook']:assert not dev.eval('byId("supply-grid").textContent.includes("Send quantity to Armory")')
  dev.eval(q.click('Inspect item','byId("supply-grid")'))
  assert dev.eval('byId("detail-body").querySelectorAll(".rules-text").length')>1
  q.capture(dev,slug+'-tablet.png')
  passed(slug+': search, full card, real cancel/start, physical approval where required, timed award once, supplies inspection and correct transfer affordance')
 # Assemble from raw base materials: prerequisite crafting is visible, not silently gifted.
 dev.eval('closeDetail();(()=>{const s=engine.fresh();s.inventory={"supplies:wood":12,"supplies:smith":1,"supplies:tinker":10};s.requirements=["Woodcarver’s Tools","Smith’s Tools","Weaver’s Tools","Tinker’s Tools"];commit(s);})();openRecipe("recipe:make-crossbow-grappling-launcher");true')
 assert dev.eval('byId("craft-now").disabled')
 dev.eval('byId("physical-materials").click();true')
 assert not dev.eval('byId("craft-now").disabled')
 operations=dev.eval('engine.plan("recipe:make-crossbow-grappling-launcher",state,1,{physical_materials:true}).operations')
 assert len(operations)==4,operations
 assert dev.eval('engine.plan("recipe:make-crossbow-grappling-launcher",state,1,{physical_materials:true}).hours')==104
 assert dev.eval('byId("detail-body").textContent.includes("3 preparation steps")')
 q.capture(dev,'launcher-raw-chain-tablet.png');passed('Launcher raw-material plan includes three preparation operations and104 total hours; no component duplication')
 # Actual source-qualified shop selector and a purchase of the new design.
 dev.eval('closeDetail();commit(engine.setSettings(state,{gold_cp:100000}));showView("shops");byId("shop-setting").value="setting:mystara";byId("shop-setting").dispatchEvent(new Event("change"));byId("shop-region").value="region:thyatis";byId("shop-region").dispatchEvent(new Event("change"));byId("shop-town").value="settlement:thyatis-city";byId("shop-town").dispatchEvent(new Event("change"));true')
 assert dev.eval('byId("shop-tabs").textContent.includes("Wayfarer’s Workshop")')
 dev.eval(q.click('Wayfarer’s Workshop','byId("shop-tabs")'))
 dev.eval('byId("shop-search").value="Katana";renderShops();true')
 assert dev.eval('byId("shop-grid").textContent.includes("Katana")')
 quote=dev.eval('engine.price("kahns:katana")');assert quote==1500
 dev.eval(q.click('Add to basket','byId("shop-grid")'));before=dev.eval('state.gold_cp');q.confirmed(dev,'byId("checkout").click();true',False);assert dev.eval('state.gold_cp')==before
 q.confirmed(dev,'byId("checkout").click();true')
 assert dev.eval('state.gold_cp')==before-quote;assert dev.eval('state.inventory["kahns:katana"]')==1
 q.capture(dev,'wayfarer-shop-tablet.png');passed('NewThyatis shop is selectable; Katana purchase cancel preserves purse and buy debits exactly15gp')
 # Device/process interruption with committed custom equipment.
 saved=dev.eval('JSON.stringify(state)');q.shell('shell','input','keyevent','3');q.launch('org.kahns.crafttable');time.sleep(.3);assert dev.eval('JSON.stringify(state)')==saved
 q.shell('shell','am','force-stop','org.kahns.crafttable');dev=connect();assert dev.eval('JSON.stringify(state)')==saved
 passed('Committed new custom gear and purse survive Home/resume and process restart')
 for width,height,font in [(320,740,'1.0'),(360,740,'1.3'),(800,1280,'1.0'),(1280,800,'1.0')]:
  q.shell('shell','wm','size',str(width)+'x'+str(height));q.shell('shell','wm','density','160');q.shell('shell','settings','put','system','font_scale',font);time.sleep(.8);dev=connect()
  viewport=dev.eval('({width:document.documentElement.clientWidth,height:innerHeight,dpr:devicePixelRatio})');devices.append(dict(physical=str(width)+'x'+str(height),density=160,font_scale=font,viewport=viewport))
  dev.eval('closeDetail();showView("recipes");clearRecipeFilters();byId("search").value="";renderRecipes();true');q.capture(dev,'workbench-'+str(width)+'-'+font+'.png')
  for slug in ['eyepatch','samurai-armor','katana','crossbow-grappling-launcher','boomerang']:
   dev.eval('inspectItem(engine.items.get('+json.dumps('kahns:'+slug)+'));true');q.paint(dev)
   bounds=dev.eval('({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,sections:Array.from(byId("detail-body").querySelectorAll(".rules-text")).map(x=>({client:x.clientWidth,scroll:x.scrollWidth}))})')
   assert bounds['client']==width and bounds['scroll']<=width+1,(slug,width,bounds)
   assert all(s['scroll']<=s['client']+1 for s in bounds['sections']),(slug,width,bounds)
   q.capture(dev,slug+'-'+str(width)+'-'+font+'.png')
   dev.eval('byId("detail-body").lastElementChild.scrollIntoView();true');q.capture(dev,slug+'-bottom-'+str(width)+'-'+font+'.png')
  dev.eval('closeDetail();showView("settings");byId("about-credits").open=true;byId("about-credits").scrollIntoView();true');q.paint(dev)
  bounds=dev.eval('({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,paragraphs:Array.from(byId("rules-credits").querySelectorAll("p")).map(x=>({client:x.clientWidth,scroll:x.scrollWidth}))})');assert bounds['client']==width and bounds['scroll']<=width+1,bounds
  assert all(s['scroll']<=s['client']+1 for s in bounds['paragraphs']),bounds
  q.capture(dev,'credits-'+str(width)+'-'+font+'.png')
 passed('Allfive new fullcards and expandedcredits fit320/360/800/1280px, including360px fontscale1.3 with no inner clipping')
 report={'version':runtime_version,'content_version':PACK['content_version'],'checks':checks,'matrix':devices,'android':q.shell('shell','getprop','ro.build.version.release').strip(),'api':q.shell('shell','getprop','ro.build.version.sdk').strip(),'webview':q.shell('shell','dumpsys','webviewupdate'),'input_method':q.shell('shell','settings','get','secure','default_input_method').strip()}
 (q.OUT/'results.json').write_text(json.dumps(report,indent=2)+'\n')
finally:
 if saved_fixture is not None:
  try:dev.eval('closeDetail();commit(engine.migrate('+saved_fixture+'));true')
  except Exception:
   dev=connect();dev.eval('closeDetail();commit(engine.migrate('+saved_fixture+'));true')
 q.shell('shell','wm','size',old_size or 'reset');q.shell('shell','wm','density',old_density or 'reset')
 if old_font and old_font!='null':q.shell('shell','settings','put','system','font_scale',old_font)
 else:q.shell('shell','settings','delete','system','font_scale')
 for sock in q.sockets:
  try:sock.close()
  except Exception:pass
 for port in q.ports:subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],capture_output=True)
