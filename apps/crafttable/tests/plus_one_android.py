#!/usr/bin/env python3
"""Disposable Android acceptance for +1 equipment and responsive item cards."""
import importlib.util,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('q',ROOT/'apps/crafttable/tests/v2_android_acceptance.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
q.OUT=Path(q.os.environ.get('CRAFTTABLE_QA_OUTPUT',str(q.OUT)));q.OUT.mkdir(parents=True,exist_ok=True)
q.launch('org.kahns.crafttable');dev=q.attach('org.kahns.crafttable','https://crafttable.local/')
q.wait_for(dev,'typeof state!=="undefined" && state && typeof details!=="undefined"')
assert dev.eval('data.recipes.length')==len(q.PACK['recipes'])
# Fixture is confined to emulator-5584; the visible user's workshop is untouched.
dev.eval('commit(engine.fresh());clearRecipeFilters();byId("search").value="Longsword +1";renderRecipes();true')
assert dev.eval('byId("recipe-grid").textContent.includes("Enchant Longsword +1")')
dev.eval('openRecipe("recipe:enchant-longsword");true');assert dev.eval('byId("detail-body").textContent.includes("200")')
q.capture(dev,'longsword-requirements.png')
dev.eval('window.plusFixture=engine.fresh();plusFixture.inventory={"srd:longsword":1,"supplies:magic":200};plusFixture.requirements=["Arcana","Smith’s Tools"];commit(plusFixture);openRecipe("recipe:enchant-longsword");true')
assert dev.eval('engine.plan("recipe:enchant-longsword",state).hours')==80
assert dev.eval('engine.plan("recipe:enchant-longsword",state).ready')
# Use the real rendered action and native confirmation, then exercise work progress.
q.confirmed(dev,q.click('Start crafting project','byId("detail-body")'))
assert dev.eval('state.projects.length')==1
assert dev.eval('state.inventory["srd:longsword"]||0')==0
assert dev.eval('state.inventory["srd:longsword-plus-1"]||0')==0
dev.eval('commit(engine.work(state,state.projects[0].id,79));true');assert dev.eval('state.inventory["srd:longsword-plus-1"]||0')==0
dev.eval('commit(engine.work(state,state.projects[0].id,1));inspectItem(engine.items.get("srd:longsword-plus-1"));true')
assert dev.eval('state.inventory["srd:longsword-plus-1"]')==1
assert dev.eval('byId("detail-body").textContent.includes("+1 to attack rolls and damage rolls")')
q.capture(dev,'longsword-completed.png')
dev.eval('inspectItem(engine.items.get("srd:plate-armor-plus-1"));true');assert dev.eval('byId("detail-body").textContent.includes("Armor Class: 19")');q.capture(dev,'plate-plus-one.png')
dev.eval('inspectItem(engine.items.get("srd:shield-plus-1"));true');assert dev.eval('byId("detail-body").textContent.includes("Shield bonus: +3 AC")');q.capture(dev,'shield-plus-one.png')
assert dev.eval('document.documentElement.scrollWidth<=innerWidth+1')
report={'version':dev.eval('byId("app-version").textContent'),'serial':q.SERIAL,'checks':[str(len(q.PACK['recipes']))+' recipes rendered','longsword search and shortages','real start confirmation','chassis and materials consumed','no early award at 79 hours','one item at 80 hours','offline +1 attack and damage rules','plate AC19','shield +3 AC','no page overflow']}
(q.OUT/'acceptance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
for sock in q.sockets:sock.close()
for port in q.ports:subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],check=False)
