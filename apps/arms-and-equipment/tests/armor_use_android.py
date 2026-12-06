#!/usr/bin/env python3
"""Actual armor-use and exported-text regression on disposable emulator-5584.
Does not alter quantities/notes; Copy handler forwards to real native clipboard.
"""
import argparse,importlib.util,json,os,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
os.environ['CRAFTTABLE_QA_OUTPUT']=str(out)
spec=importlib.util.spec_from_file_location('q',ROOT/'apps/crafttable/tests/v2_android_acceptance.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
checks=[]
try:
 q.launch('org.completeguide.armory');d=q.attach('org.completeguide.armory','https://armory.local/');q.wait_for(d,'typeof inspect==="function"&&typeof itemDetails!=="undefined"')
 for slug in ['plate-armor','chain-mail','leather-armor','shield','shield-plus-1','mithral-armor-plate','animated-shield']:
  id='open5e-srd-2024:srd-2024_'+slug;d.eval('if(!document.getElementById("workshop-bag").hidden)closeInspection();inspect('+json.dumps(id)+');true');d.eval('itemDetails');q.wait_for(d,'Array.from(inspection.querySelectorAll("details")).some(x=>x.firstElementChild.textContent==="Ordinary 2024 armor use")')
  context=d.eval('Array.from(inspection.querySelectorAll("details")).find(x=>x.firstElementChild.textContent==="Ordinary 2024 armor use").innerText');whole=d.eval('inspection.innerText')
  assert 'ordinary 2024 rules' in context and 'special abilities can change' in context
  if slug in ['plate-armor','chain-mail']:
   threshold=15 if slug=='plate-armor' else 13;assert 'below '+str(threshold)in context and '10 ft'in context and 'Meeting the requirement avoids'in context
  else:assert 'Strength penalty'not in context
  if slug in ['shield','shield-plus-1','animated-shield']:
   assert 'only if you have shield training'in context and 'Utilize action'in context;assert 'D20 Tests'not in context and 'prevents spellcasting'not in context
  else:assert 'D20 Tests involving Strength or Dexterity'in context and 'prevents spellcasting'in context
  if slug=='mithral-armor-plate':assert 'Strength requirement\nNone'in whole
  if slug=='animated-shield':assert 'hands-free'in whole or 'hands free'in whole
  copied=d.eval('(()=>{const real=Armory;let copy;window.Armory={copyEntry:(title,text)=>{copy={title,text,ok:real.copyEntry(title,text)};return copy.ok;}};try{Array.from(inspection.querySelectorAll("button")).find(b=>b.textContent==="Copy entry").click();return copy;}finally{window.Armory=real;}})()');assert copied['ok']and 'ordinary 2024 rules'in copied['text']
  if slug in ['plate-armor','chain-mail']:assert 'below '+str(threshold)in copied['text']and'10 ft'in copied['text']
  q.paint(d);time.sleep(.5);image=q.subprocess.check_output([*q.ADB,'exec-out','screencap','-p']);(out/(slug+'.png')).write_bytes(image)
  d.eval('Array.from(inspection.querySelectorAll("details")).find(x=>x.firstElementChild.textContent==="Ordinary 2024 armor use").scrollIntoView({block:"start"});true');q.paint(d);time.sleep(.5);(out/(slug+'-context.png')).write_bytes(q.subprocess.check_output([*q.ADB,'exec-out','screencap','-p']))
  checks.append({'id':id,'passed':True,'shared_context':context,'copy':copied,'visible_card':whole});print('PASS actual '+slug+' operative rules/Copy',flush=True)
 (out/'results.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'method':'Real Android item cards and native clipboard writes; guidance is descriptive. No character/combat simulator is claimed.','database_sha256':d.eval('Armory.contentFingerprint()')},indent=2)+'\n')
finally:
 for sock in q.sockets:
  try:sock.close()
  except Exception:pass
 for port in q.ports:q.shell('forward','--remove','tcp:'+port)
