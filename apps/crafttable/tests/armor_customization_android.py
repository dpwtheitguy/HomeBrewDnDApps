#!/usr/bin/env python3
"""Real armor-instance installation controls on disposable emulator5584 only.
Preserves workshop content and restores display settings in finally.
"""
from pathlib import Path
import importlib.util,json,subprocess,time
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('q',ROOT/'apps/crafttable/tests/v2_android_acceptance.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
q.OUT=Path(q.os.environ.get('CRAFTTABLE_QA_OUTPUT',str(q.OUT)));q.OUT.mkdir(exist_ok=True,parents=True)
checks=[];matrix=[];original=None

def connect():
 q.launch('org.kahns.crafttable');time.sleep(.8)
 for attempt in range(5):
  try:
   d=q.attach('org.kahns.crafttable','https://crafttable.local/');q.wait_for(d,'typeof state!=="undefined"&&state&&typeof details!=="undefined"');q.paint(d);return d
  except Exception:
   if attempt==4:raise
   time.sleep(.3)
def passed(text):checks.append(text);print('PASS '+text,flush=True);(q.OUT/'armor-partial.json').write_text(json.dumps(checks,indent=2))
def display_override(kind):return next((line.split(': ',1)[1] for line in q.shell('shell','wm',kind).splitlines() if line.startswith('Override ')),None)
old_size,old_density=display_override('size'),display_override('density');old_font=q.shell('shell','settings','get','system','font_scale').strip()
try:
 dev=connect();original=dev.eval('JSON.stringify(state)');version=dev.eval('byId("app-version").textContent');assert dev.eval('state.schema_version')==3
 dev.eval('closeDetail();(()=>{let s=engine.fresh();s.inventory={"srd:scale-mail-plus-1":2,"srd:scale-mail":2,"supplies:smith":50};s.requirements=["Smith’s Tools"];s.gold_cp=10000;commit(s);})();showView("supplies");byId("owned-only").checked=true;byId("supply-search").value="Scale Mail +1";renderSupplies();true')
 assert dev.eval('byId("supply-grid").textContent.includes("Customize one armor")')
 dev.eval(q.click('Customize one armor','byId("supply-grid")'))
 dev.eval('byId("equipment-label").value="Thyatian Sentinel +1";byId("equipment-notes").value="Gift from my captain. Keep the blue lining.";true')
 before=dev.eval('JSON.stringify(state)');q.confirmed(dev,'byId("save-equipment-details").click();true',False);assert dev.eval('JSON.stringify(state)')==before
 assert dev.eval('byId("equipment-notes").value')=='Gift from my captain. Keep the blue lining.'
 q.confirmed(dev,'byId("save-equipment-details").click();true')
 assert dev.eval('state.equipment_instances.length')==1
 armor=dev.eval('state.equipment_instances[0]');id=armor['id'];assert armor['item_id']=='srd:scale-mail-plus-1';assert dev.eval('state.inventory["srd:scale-mail-plus-1"]')==1
 assert dev.eval('byId("equipment-grid").textContent.includes("Thyatian Sentinel +1")')
 passed('Real personalize cancel preserves draft; confirm moves exactly one+1 suit into a stable named instance with notes')
 dev.eval(q.click('Add armor spikes','byId("equipment-grid")'));assert dev.eval('byId("start-armor-modification").disabled')
 text=dev.eval('byId("detail-body").textContent');assert '16 work hours' in text and '25 ×' in text and 'homebrew' in text
 dev.eval('byId("modification-dm-approved").click();true');assert not dev.eval('byId("start-armor-modification").disabled')
 # Material drilldown preserves current armor and approval.
 dev.eval('byId("detail-body").querySelector(".item-link").click();true');dev.eval(q.click('Back to armor installation','byId("detail-body")'))
 assert dev.eval('byId("modification-dm-approved").checked')
 before=dev.eval('JSON.stringify(state)');q.confirmed(dev,'byId("start-armor-modification").click();true',False);assert dev.eval('JSON.stringify(state)')==before
 q.confirmed(dev,'byId("start-armor-modification").click();true')
 assert dev.eval('state.inventory["supplies:smith"]')==25 and dev.eval('state.inventory["srd:scale-mail-plus-1"]')==1
 assert dev.eval('state.equipment_instances[0].id')==id
 assert dev.eval('state.equipment_projects.length')==1 and dev.eval('state.equipment_projects[0].status')=='active'
 assert dev.eval('byId("project-count").textContent')=='1'
 passed('DM gate, material drilldown, native cancel/start and16hour lock consume25materials once without duplicating armor')
 dev.eval('showView("supplies");renderSupplies();true');assert dev.eval('byId("equipment-grid").querySelector("[data-modification-id]").disabled')
 assert not dev.eval('byId("equipment-grid").textContent.includes("Send quantity")')
 dev.eval('showView("projects");byId("project-grid").querySelector(".equipment-project input").value="8";'+q.click('Log installation hours','byId("project-grid")'))
 assert dev.eval('state.equipment_projects[0].hours')==8
 pending=dev.eval('JSON.stringify(state)');(q.OUT/'pending-equipment-backup.json').write_text(pending)
 q.shell('shell','input','keyevent','3');q.launch('org.kahns.crafttable');time.sleep(.3);assert dev.eval('JSON.stringify(state)')==pending
 q.shell('install','-r',str(ROOT/'outputs/kahns-crafttable-debug.apk'));q.shell('shell','am','force-stop','org.kahns.crafttable');dev=connect();assert dev.eval('JSON.stringify(state)')==pending
 passed('Named+1 armor, notes, committed materials and eight logged hours survive Home, signedAPK reinstall and process interruption')
 # Native save shape guard as well as JS restore validation.
 result=dev.eval('(()=>{const x=JSON.parse(Workshop.load());x.revision=state.revision+1;delete x.equipment_instances;return Workshop.save(JSON.stringify(x),state.revision)})()');assert 'Invalid owned equipment' in result
 dev.eval('showView("settings");byId("restore-text").value=JSON.stringify(Object.assign({},state,{equipment_projects:null}));byId("restore").click();true');assert dev.eval('JSON.stringify(state)')==pending
 dev.eval('byId("restore-text").value='+json.dumps(pending)+';true');q.confirmed(dev,'byId("restore").click();true')
 assert dev.eval('state.equipment_projects[0].hours')==8 and dev.eval('state.equipment_instances[0].id')==id
 passed('Pending backup restores through real confirmation; malformed new collections reject without mutating saved ownership')
 dev.eval('showView("projects");byId("project-grid").querySelector(".equipment-project input").value="8";'+q.click('Log installation hours','byId("project-grid")'))
 assert dev.eval('state.equipment_projects[0].status')=='complete';assert dev.eval('state.equipment_instances[0].modifications.length')==1
 assert dev.eval('state.equipment_instances[0].id')==id and dev.eval('state.equipment_instances[0].item_id')=='srd:scale-mail-plus-1'
 assert dev.eval('state.equipment_instances[0].notes')=='Gift from my captain. Keep the blue lining.'
 assert dev.eval('state.inventory["srd:scale-mail-plus-1"]')==1
 assert not dev.eval('byId("project-grid").textContent.includes("Log installation hours")')
 completed=dev.eval('JSON.stringify(state)');(q.OUT/'completed-equipment-backup.json').write_text(completed)
 dev.eval('showView("supplies");'+q.click('Inspect armor','byId("equipment-grid")'))
 text=dev.eval('byId("detail-body").textContent')
 for phrase in ['Armor Class: 15','Armor Spikes','1d4 Piercing damage + your Strength modifier','Once on each of your turns','Gift from my captain','Combined guide appraisal']:assert phrase in text,phrase
 links=dev.eval('Array.from(byId("detail-body").querySelectorAll("a.source-link")).map(a=>a.href)');assert any('UnarmedStrike' in u for u in links) and any('battlerager' in u for u in links)
 dev.eval('closeDetail();showView("supplies");true');assert not dev.eval('byId("equipment-grid").querySelector("[data-modification-id]")!==null')
 passed('Completion installs exactly one modification on original+1 armor; fullrules/notes/both sources remain inspectable and repeated award controls disappear')
 # Correct completion through real History control, preserving object identity.
 dev.eval('showView("history");true');q.confirmed(dev,q.click('Correct this transaction','byId("history-grid")'))
 assert dev.eval('state.equipment_projects[0].status')=='active' and dev.eval('state.equipment_projects[0].hours')==8
 assert dev.eval('state.equipment_instances[0].modifications.length')==0
 dev.eval('showView("settings");byId("restore-text").value='+json.dumps(completed)+';true');q.confirmed(dev,'byId("restore").click();true')
 assert dev.eval('state.equipment_instances[0].modifications.length')==1 and dev.eval('state.equipment_instances[0].id')==id
 passed('History correction reopens original installation safely; completed backup restores exact modified ownership')
 # Rename installed instance through real controls; interruption of unsaved notes stays visible until modal is dismissed.
 dev.eval('showView("supplies");'+q.click('Edit name & notes','byId("equipment-grid")'))
 dev.eval('byId("equipment-label").value="Sentinel Armor +1";byId("equipment-notes").value="Blue lining; spikes fitted at Threshold.";byId("equipment-notes").focus();true')
 q.shell('shell','input','keyevent','3');q.launch('org.kahns.crafttable');time.sleep(.3);assert dev.eval('byId("equipment-notes").value')=='Blue lining; spikes fitted at Threshold.'
 dev.eval('byId("save-equipment-details").click();true');assert dev.eval('state.equipment_instances[0].label')=='Sentinel Armor +1';assert dev.eval('state.equipment_instances[0].modifications.length')==1
 passed('Editing names/notes on installed armor preserves modification and survives Home/resume before Save')
 for width,height,font in [(320,740,'1.0'),(360,740,'1.3'),(1280,800,'1.0')]:
  q.shell('shell','wm','size',f'{width}x{height}');q.shell('shell','wm','density','160');q.shell('shell','settings','put','system','font_scale',font);time.sleep(.9);dev=connect()
  dev.eval('closeDetail();showView("supplies");byId("supply-search").value="";byId("owned-only").checked=true;renderSupplies();true');q.capture(dev,f'armor-owned-{width}.png')
  dev.eval(q.click('Inspect armor','byId("equipment-grid")'));q.paint(dev)
  bounds=dev.eval('({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,sections:Array.from(byId("detail-body").querySelectorAll(".rules-text")).map(x=>({client:x.clientWidth,scroll:x.scrollWidth}))})')
  assert bounds['client']==width and bounds['scroll']<=width+1,bounds
  assert all(x['scroll']<=x['client']+1 for x in bounds['sections']),bounds
  q.capture(dev,f'armor-inspect-{width}.png');dev.eval('byId("detail-backdrop").scrollTop=byId("detail-backdrop").scrollHeight;true');q.capture(dev,f'armor-spikes-rules-{width}.png')
  dev.eval('closeDetail();showView("projects");true');q.capture(dev,f'armor-project-{width}.png')
  matrix.append({'physical':f'{width}x{height}','density':160,'font_scale':font,'bounds':bounds})
 passed('Settled320px/360pxenlarged/tablet armor cards, longrules and installation projects stay inside physical viewport')
 result={'version':version,'serial':q.SERIAL,'checks':checks,'matrix':matrix};(q.OUT/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':len(checks),'version':version}),flush=True)
finally:
 if original is not None:
  try:dev.eval('closeDetail();commit(engine.migrate('+original+'));true')
  except Exception:pass
 q.shell('shell','wm','size',old_size or 'reset');q.shell('shell','wm','density',old_density or 'reset')
 if old_font and old_font!='null':q.shell('shell','settings','put','system','font_scale',old_font)
 else:q.shell('shell','settings','delete','system','font_scale')
 for sock in q.sockets:sock.close()
 for port in q.ports:subprocess.run([*q.ADB,'forward','--remove','tcp:'+port],check=False)
