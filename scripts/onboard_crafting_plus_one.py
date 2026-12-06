#!/usr/bin/env python3
"""Append standard +1 weapon, suit and shield routes from the frozen SRD catalog.
No arbitrary +1 bonus is assigned to unrelated objects. Shields require a
DM-approved tool route because the published tools table does not assign one.
"""
import json, sqlite3, tempfile, hashlib
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
SOURCE='https://www.dndbeyond.com/sources/dnd/br-2024/magic-items'
def apply():
 path=ROOT/'catalog/crafting/crafting.json'
 p=json.loads(path.read_text()); items={i['catalog_item_id']:i for i in p['items'] if i['catalog_item_id']}; recipes={r['id']:r for r in p['recipes']}
 with ZipFile(ROOT/'builds/shared-item-catalog-latest.zip') as z,tempfile.TemporaryDirectory() as td:
  m=json.loads(z.read('manifest.json'))
  with sqlite3.connect(z.extract(m['database'],td)) as db:
   records={x['id']:x for (raw,) in db.execute('select data_json from items') for x in [json.loads(raw)]}
 baseline={k:{x['id']:hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest() for x in p[k]} for k in ['items','recipes','processes','shops']}
 added=[]
 for x in sorted(records.values(),key=lambda x:x['id']):
  if x['source_id']!='open5e-srd-2024' or not x['id'].endswith('-plus-1') or not (x['mechanics'].get('weapon') or x['mechanics'].get('armor')): continue
  slug=x['id'].split('_',1)[1][:-7]; base_id=x['id'][:-7]; base=records[base_id]
  if base_id not in items:
   assert slug=='shield'
   shield={'id':'srd:shield','name':'Shield','tags':['equipment','chassis'],'price_cp':1000,'summary':'A held shield adds +2 AC only if you have shield training. Don or doff it with the Utilize action.','ruleset':'dnd-2024','catalog_item_id':base_id,'icon':'shield','unit':'each','source_url':'https://www.dndbeyond.com/sources/dnd/br-2024/equipment','source_value_cp':1000,'price_basis':'source-list-value','appraisal_note':'Standard equipment list price.'}
   p['items'].append(shield);items[base_id]=shield
  b=items[base_id]; rid='recipe:enchant-'+slug
  if rid in recipes:continue
  suit=bool(x['mechanics'].get('armor')) and slug!='shield'; material=2000 if suit else 200; hours=400 if suit else 80
  tool=('DM-approved shield crafting tool' if slug=='shield' else recipes['recipe:make-'+slug]['requirements'][0])
  # Neither published magic-item tool routes nor Smith's craft list assign
  # firearms. Preserve the gap as an explicit DM decision, not a source fact.
  if tool=='Tinker’s Tools':tool='DM-approved firearm enchanting tool'
  iid='srd:'+slug+'-plus-1'; name=base['name']+' +1'
  summary=('Adds +3 total AC while holding this shield if you have shield training (+2 normal, +1 magic).' if slug=='shield' else 'Adds +1 AC to the ordinary armor profile.' if suit else '+1 to attack and damage rolls; retains the ordinary weapon’s damage, properties and mastery.')
  item={'id':iid,'name':name,'tags':['equipment'],'price_cp':material*200+b['price_cp'],'summary':summary,'ruleset':'dnd-2024','catalog_item_id':x['id'],'icon':b['icon'],'unit':'each','source_url':SOURCE,'source_value_cp':material*200+b['price_cp'],'price_basis':'source-list-value','appraisal_note':'2024 rarity reference value plus mundane equipment list cost; crafting expenditure is separate.'}
  route_note = ('Shield tool selection requires DM approval; no published universal shield-tool assignment.' if slug=='shield' else 'Firearm enchanting tool selection requires DM approval. The published magic-item tool table does not assign firearms; Tinker’s Tools manufacture the ordinary firearm but do not establish its enchanting tool.' if slug in ('pistol','musket') else '')
  recipe={'id':rid,'version':1,'name':'Enchant '+name,'ruleset':'dnd-2024','inputs':[{'item_id':b['id'],'quantity':1},{'item_id':'supplies:magic','quantity':material}],'outputs':[{'item_id':iid,'quantity':1}],'process_id':'process:enchant-'+slug,'requirements':['Arcana',tool],'source_url':SOURCE,'changes':route_note, 'category':'Enchanting','physical_materials_required':False}
  step=f'Supply one ordinary {base["name"]} and {material:,} gp of appropriate magical materials. Confirm Arcana proficiency and access to and proficiency with {tool}.'
  process={'id':recipe['process_id'],'steps':[{'order':1,'text':step},{'order':2,'text':f'Spend {hours//8} eight-hour workdays ({hours} work hours). The ordinary item may be owned, purchased, or crafted separately. Its cost is additional to the magical materials.'},{'order':3,'text':f'The ordinary item and materials are consumed for one {name}. This plain enhancement casts no spells and requires no prepared spell or spell-slot expenditure. The DM determines suitable magical materials and their availability.'}],'duration_hours':hours,'check':None,'completion':'Consume inputs on start. Add output once after all work hours are logged.'}
  p['items'].append(item);p['recipes'].append(recipe);p['processes'].append(process);added.append(rid)
 if not any(s['id']=='shop:equipment-chassis' for s in p['shops']):
  p['shops'].append({'id':'shop:equipment-chassis','name':'Shieldwright’s Counter','region':'Thyatis City · Mystara · Standard','description':'Original campaign supplier of ordinary shields for enchantment. Standard guide prices; shield crafting tool choice needs DM approval.','tags':['chassis'],'core_quantity':20,'price_multiplier':1})
 if added:
  p['content_version']='2026-11-19.1';path.write_text(json.dumps(p,indent=2,ensure_ascii=False)+'\n')
  (ROOT/'catalog/crafting/plus-one-2026-11-19.json').write_text(json.dumps({'source':SOURCE,'scope':'38 standard weapons, 12 armor suits and shield; ammunition and wands are separate item families.','baseline':baseline,'added_recipes':added,'expected_counts':{k:len(p[k]) for k in ['items','recipes','processes','shops']}},indent=2,ensure_ascii=False)+'\n')
 directory_path=ROOT/'catalog/merchants/directory.json'
 directory=json.loads(directory_path.read_text())
 if not any(m['id']=='merchant:thyatis-shieldwright' for m in directory['merchants']):
  directory['merchants'].append({'id':'merchant:thyatis-shieldwright','name':'Shieldwright’s Counter','setting_id':'setting:mystara','region_id':'region:thyatis','settlement_id':'settlement:thyatis-city','provenance_kind':'original-campaign-shop','description':'Original campaign supplier of ordinary shields for enchanting.','crafttable_shop_id':'shop:equipment-chassis','price_tier':'standard'})
  directory['content_version']='2026-11-19.1';directory_path.write_text(json.dumps(directory,indent=2,ensure_ascii=False)+'\n')
 print({k:len(p[k]) for k in ['items','recipes','processes','shops']})
if __name__=='__main__':apply()
