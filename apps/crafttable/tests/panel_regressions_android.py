#!/usr/bin/env python3
"""Review-found UI regressions on disposable API29 emulator-5584 only.

Preserves the workshop fixture and restores display/font settings in finally.
Tests the real packaged rendering, not CSS/source string approximations.
"""
import importlib.util,json,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('q',ROOT/'apps/crafttable/tests/v2_android_acceptance.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
q.OUT=Path(q.os.environ.get('CRAFTTABLE_QA_OUTPUT',str(q.OUT)));q.OUT.mkdir(parents=True,exist_ok=True)
def override(kind):
 text=q.shell('shell','wm',kind)
 return next((line.split(': ',1)[1] for line in text.splitlines() if line.startswith('Override ')),None)
old_size,old_density=override('size'),override('density');old_font=q.shell('shell','settings','get','system','font_scale').strip();saved=None;checks=[]
try:
 q.shell('shell','wm','size','320x800');q.shell('shell','wm','density','160');q.shell('shell','settings','put','system','font_scale','1');time.sleep(.8)
 q.launch('org.kahns.crafttable');dev=q.attach('org.kahns.crafttable','https://crafttable.local/');q.wait_for(dev,'typeof state!=="undefined"&&state&&typeof details!=="undefined"')
 saved=dev.eval('JSON.stringify(state)');dev.eval('commit(engine.fresh());showView("plans");true')
 assert dev.eval('byId("plans-summary").textContent.includes("No saved goals yet")')
 assert not dev.eval('byId("plans-summary").textContent.includes("Instant alchemy")');checks.append('Empty plans explain next step rather than claiming instant alchemy')
 dev.eval('showView("settings");byId("about-credits").open=true;byId("about-credits").scrollIntoView();true');q.paint(dev)
 bounds=dev.eval('({layout:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,inner:innerWidth,paragraphs:Array.from(byId("rules-credits").querySelectorAll("p")).map(p=>({width:p.clientWidth,scroll:p.scrollWidth}))})')
 assert bounds['layout']==320,bounds
 assert bounds['scroll']<=bounds['layout']+1,bounds
 assert bounds['paragraphs'] and all(p['scroll']<=p['width']+1 for p in bounds['paragraphs']),bounds
 q.capture(dev,'credits-320.png');checks.append('Expanded credits URLs wrap within actual320px layout and paragraph bounds')
 dev.eval('closeDetail();showView("recipes");openRecipe("recipe:enchant-longsword");true');q.paint(dev)
 heights=dev.eval('Array.from(byId("detail-body").querySelectorAll("button")).filter(b=>b.textContent==="Compare shops").map(b=>b.getBoundingClientRect().height)')
 assert heights and min(heights)>=44,heights;checks.append('Every rendered Compare shops button is at least44px high')
 dev.eval('closeDetail();showView("supplies");byId("sample").click();true')
 assert dev.eval('state.mode')=='all'
 assert dev.eval('byId("notice").textContent.includes("BG3 sample herb")')
 assert not dev.eval('byId("notice").textContent.includes("in BG3 mode")');checks.append('All sample action preserves filter and describes source without claiming mode change')
 results=dev.eval('data.recipes.filter(r=>r.ruleset==="bg3").map(r=>{openRecipe(r.id);const text=byId("detail-body").textContent;return {id:r.id,ok:text.includes("know the recipe")&&text.includes("outside combat")&&text.includes("DM’s approval")}})')
 assert len(results)==26 and all(row['ok'] for row in results),results;checks.append('All26 nativeBG3 recipe dialogs disclose known-recipe/out-of-combat/tabletop-approval limits')
 for slug in ['shield','shield-plus-1']:
  dev.eval('inspectItem(engine.items.get('+json.dumps('srd:'+slug)+'));true')
  assert dev.eval('byId("detail-body").textContent.includes("only if you have shield training")')
 checks.append('Ordinary and+1 shield cards require shield training')
 dev.eval('openRecipe("recipe:enchant-pistol");true')
 assert dev.eval('byId("detail-body").textContent.includes("Firearm enchanting tool selection requires DM approval")')
 assert dev.eval('byId("detail-body").textContent.includes("25% in another settlement")');checks.append('Firearm exception and exact settlement availability policy are visible')
 q.capture(dev,'firearm-320.png')
 result={'version':dev.eval('byId("app-version").textContent'),'serial':q.SERIAL,'checks':checks,'credits_bounds':bounds,'compare_shop_heights':heights,'bg3_recipe_checks':results}
 (q.OUT/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':len(checks),'report':str(q.OUT/'results.json')},indent=2))
finally:
 if saved is not None:
  try:dev.eval('closeDetail();commit(engine.migrate('+saved+'));true')
  except Exception:pass
 q.shell('shell','wm','size',old_size or 'reset');q.shell('shell','wm','density',old_density or 'reset')
 if old_font and old_font!='null':q.shell('shell','settings','put','system','font_scale',old_font)
 else:q.shell('shell','settings','delete','system','font_scale')
 for sock in q.sockets:sock.close()
 for port in q.ports:subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],check=False)
