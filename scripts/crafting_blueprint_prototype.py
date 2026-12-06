#!/usr/bin/env python3
"""Research-only compositional crafting proof; not imported by either Android app.

A source name is inspiration, not permission to inherit all its powers. The
published rarity table supplies a budget only after a valid rarity is chosen.
This prototype validates accounting/graph invariants, not gameplay balance.
"""
from copy import deepcopy
from decimal import Decimal
import hashlib,json,math
from urllib.parse import urlsplit
RARITY={'common':(5000,40),'uncommon':(20000,80),'rare':(200000,400),'very-rare':(2000000,1000),'legendary':(10000000,2000)}
MAGIC='https://www.dndbeyond.com/sources/dnd/br-2024/magic-items'
EQUIPMENT='https://www.dndbeyond.com/sources/dnd/br-2024/equipment'
# Only these recognized fields describe the current spellcasting mechanics.
# Labels, provenance and arbitrary annotations must never disguise duplication.
# This is structural equivalence, not an NLP proof of synonymous rule text.
POWER_MECHANICAL_FIELDS=('kind','activation','spell','requires_attunement','recharge','last_charge_risk','charges','requires_prepared_spells_each_crafting_day','charges_per_cast','uses_caster_spell_slots','requires_casting_components','item_casting_policy','spell_level','save_dc')
def graph_check(nodes):
 if not isinstance(nodes,list) or not nodes:raise ValueError('Construction steps must be a nonempty list')
 for node in nodes:
  if not isinstance(node,dict) or not isinstance(node.get('id'),str) or not node['id'].strip() or not isinstance(node.get('requires'),list) or any(not isinstance(x,str) for x in node['requires']):raise ValueError('Malformed construction step')
 by={n['id']:n for n in nodes}
 if len(by)!=len(nodes):raise ValueError('Duplicate construction step')
 active=set();done=set()
 def visit(id):
  if id not in by:raise ValueError('Unresolved construction dependency')
  if id in active:raise ValueError('Cyclic construction plan')
  if id in done:return
  active.add(id)
  for dep in by[id]['requires']:visit(dep)
  active.remove(id);done.add(id)
 for id in by:visit(id)
 terminals=set(by)-{dependency for node in nodes for dependency in node['requires']}
 if len(terminals)!=1:raise ValueError('Construction must lead to one finished output, without disconnected steps')
 return True

def rarity_budget(rarity,consumable=False,spell_scroll=False):
 if type(consumable) is not bool or type(spell_scroll) is not bool:raise ValueError('Consumable and scroll policies must be explicit booleans')
 if spell_scroll:raise ValueError('Spell Scrolls need their own level-specific schedule')
 if rarity not in RARITY:raise ValueError('No automatic crafting price for artifact, varying or unapproved rarity')
 cp,hours=RARITY[rarity]
 if consumable:cp//=2;hours//=2
 return {'magic_material_cp':cp,'solo_hours':hours,'basis':MAGIC}

def compose(chassis,inspiration,modules,cosmetics,approved_rarity,approval=False):
 if approval is not True:raise ValueError('Whole-item DM approval required; source rarity is not automatic combined-item approval')
 if not isinstance(chassis,dict):raise ValueError('Physical chassis must be an object')
 for field in ['raw_material_cp','craft_hours']:
  if type(chassis.get(field)) is not int or chassis[field]<0:raise ValueError('Invalid chassis cost or work hours')
 if chassis['craft_hours']==0:raise ValueError('A from-scratch physical chassis needs work time')
 if not isinstance(chassis.get('tools'),list) or not chassis['tools'] or any(not isinstance(x,str) or not x.strip() for x in chassis['tools']):raise ValueError('Chassis tool requirements are incomplete')
 if type(chassis.get('weight_lb')) not in (int,float) or not math.isfinite(chassis['weight_lb']) or chassis['weight_lb']<0:raise ValueError('Invalid chassis weight')
 def https(url):
  return isinstance(url,str) and urlsplit(url).scheme=='https' and bool(urlsplit(url).netloc)
 if not https(chassis.get('source_url')):raise ValueError('Chassis requires an HTTPS source')
 if not isinstance(modules,list):raise ValueError('Power packages must be a list')
 if not isinstance(cosmetics,list):raise ValueError('Cosmetics must be a list')
 if not modules:raise ValueError('Choose explicit powers; an inspiration name does not grant them')
 if any(not isinstance(m,dict) or not isinstance(m.get('id'),str) or not m['id'].strip() for m in modules):raise ValueError('Invalid power identity')
 if len({m['id'] for m in modules})!=len(modules):raise ValueError('Duplicate power package; resolve stacking and whole-item balance explicitly')
 fingerprints=[]
 for module in modules:
  effect={k:module[k] for k in POWER_MECHANICAL_FIELDS if k in module}
  fingerprints.append(hashlib.sha256(json.dumps(effect,sort_keys=True).encode()).hexdigest())
 if len(set(fingerprints))!=len(fingerprints):raise ValueError('Renamed identical power package; resolve stacking rather than charging for the same effect twice')
 if any(m.get('complete_rules') is not True or not isinstance(m.get('source_urls'),list) or not m['source_urls'] or any(not https(u) for u in m['source_urls']) for m in modules):raise ValueError('Incomplete power package')
 if any(m.get('requires_spell_review') is not False for m in modules):raise ValueError('Resolve crafting spell preparation before construction')
 for module in modules:
  if module.get('kind')!='spellcasting':raise ValueError('This prototype currently supports spellcasting power packages only')
  for field in ['activation','spell','requires_attunement','recharge','last_charge_risk']:
   if not isinstance(module.get(field),str) or not module[field].strip():raise ValueError('Missing spellcasting field: '+field)
  if type(module.get('charges')) is not int or module['charges']<1:raise ValueError('Invalid charge pool')
  if not isinstance(module.get('requires_prepared_spells_each_crafting_day'),list) or not module['requires_prepared_spells_each_crafting_day']:raise ValueError('Missing crafting spell preparation')
  if any(not isinstance(spell,str) or not spell.strip() for spell in module['requires_prepared_spells_each_crafting_day']):raise ValueError('Invalid prepared spell')
  per_cast=module.get('charges_per_cast')
  if not isinstance(per_cast,dict) or any(type(per_cast.get(k)) is not int for k in ['minimum','maximum']) or not 1<=per_cast['minimum']<=per_cast['maximum']<=module['charges']:raise ValueError('Invalid per-cast charges')
  if module.get('uses_caster_spell_slots') is not False or module.get('requires_casting_components') is not False:raise ValueError('This module needs an explicit item-casting slot/component policy')
 budget=rarity_budget(approved_rarity)
 decor=deepcopy(cosmetics)
 for row in decor:
  if not isinstance(row,dict):raise ValueError('Invalid cosmetic record')
  if type(row.get('cost_cp')) is not int or row['cost_cp']<0 or type(row.get('hours')) is not int or row['hours']<0:raise ValueError('Invalid cosmetic accounting')
  if type(row.get('weight_delta_lb',0)) not in (int,float) or not math.isfinite(row.get('weight_delta_lb',0)) or row.get('weight_delta_lb',0)<0:raise ValueError('Invalid ornament weight')
  if row.get('gameplay_changes') is not False:raise ValueError('Gameplay changes are powers/material modifications, not cosmetics')
  if not isinstance(row.get('required_tools',[]),list) or any(not isinstance(tool,str) or not tool.strip() for tool in row.get('required_tools',[])):raise ValueError('Invalid cosmetic tool requirements')
 costs=[{'kind':'base physical materials','cost_cp':chassis['raw_material_cp']},{'kind':'magical materials','cost_cp':budget['magic_material_cp']}]+[{'kind':x['name'],'cost_cp':x['cost_cp']} for x in decor]
 nodes=[{'id':'gather-base','operation':'Acquire suitable mundane materials; no original named relic required','requires':[],'hours':0},{'id':'form-base','operation':'Craft the selected physical chassis','requires':['gather-base'],'hours':chassis['craft_hours']}]
 last='form-base'
 for n,row in enumerate(decor):
  id='cosmetic-'+str(n+1);nodes.append({'id':id,'operation':row['name'],'requires':[last],'hours':row['hours']});last=id
 nodes.append({'id':'enchant','operation':'Apply only approved explicit power packages; prepare required spells on every workday','requires':[last],'hours':budget['solo_hours']})
 graph_check(nodes)
 return {'schema_version':1,'status':'research prototype; not a published recipe','inspiration':inspiration,'authenticity':'New inspired construction, not the unique original relic','chassis':deepcopy(chassis),'cosmetics':decor,'power_packages':deepcopy(modules),'whole_item_rarity':approved_rarity,'whole_item_approval':'Simulated approval in research fixture; no real DM approval claimed','cost_lines':costs,'total_cost_cp':sum(x['cost_cp'] for x in costs),'solo_hours':sum(n['hours'] for n in nodes),'weight_lb_estimate':chassis['weight_lb']+sum(x.get('weight_delta_lb',0) for x in decor),'requirements':{'tool_proficiencies_and_access':list(dict.fromkeys(chassis['tools']+[tool for x in decor for tool in x.get('required_tools',[])])),'skill_proficiencies':['Arcana'],'spells_prepared_on_each_enchanting_day':list(dict.fromkeys(spell for m in modules for spell in m['requires_prepared_spells_each_crafting_day'])),'enchanting_workdays':budget['solo_hours']/8,'dm_approval':'Whole item, material availability, quoted ornament appraisals and fractional-currency policy'},'graph':nodes,'limits':['Rarity and power combination remain a homebrew balance decision.','Crafting material availability remains subject to DM adjudication.','Enchantment time excludes assistants; cosmetic/setting work time and material prices are authored estimates.','This research prototype is not an installed Android feature.']}

def excalibur_club():
 # FiveCP is a disclosed fractional-currency research policy, not a claim
 # that the published rounding ambiguity or app's whole-GP policy is resolved.
 chassis={'id':'prototype:club','name':'Club','category':'simple-melee','source_url':EQUIPMENT,'damage':'1d4 Bludgeoning + Strength modifier','properties':['Light'],'mastery':'Slow, only when unlocked by a feature','reach_ft':5,'weight_lb':2,'proficiency':'Simple Melee weapon; Strength attack; add Proficiency Bonus only if proficient','raw_material_cp':5,'craft_hours':8,'tools':['Woodcarver’s Tools'],'raw_material_policy':'Uses 5 CP half-list value for this research plan. Current Android whole-GP convention differs and must be made configurable before import.'}
 module={'id':'prototype:wand-of-fireballs-power','kind':'spellcasting','name':'Fireball casting, based on the 2024 Wand of Fireballs','source_urls':['https://www.dndbeyond.com/sources/dnd/br-2024/magic-items-a-z#WandofFireballs',MAGIC],'complete_rules':True,'requires_spell_review':False,'requires_prepared_spells_each_crafting_day':['Fireball'],'requires_attunement':'Spellcaster','activation':'Hold the club; cast with the spell’s normal 1-action casting time (Magic action). Does not replace one attack in Extra Attack.','uses_caster_spell_slots':False,'requires_casting_components':False,'item_casting_policy':'Casting from this item expends its charges, not the user’s spell slots; no Verbal, Somatic or Material components are needed unless an item rule explicitly changes that. Decorative diamonds are not consumed when casting.','charges':7,'charges_per_cast':{'minimum':1,'maximum':3},'spell_level':'3 for 1 charge; +1 spell level for each additional charge, maximum 5','save_dc':15,'spell':'Fireball: 150-ft range; 20-ft-radius Sphere; Dexterity save; 8d6 Fire at level 3, +1d6 per higher level; half damage on a successful save; instantaneous; no Concentration. Flammable objects in the area that are not worn or carried start burning. Apply normal spell targeting, Sphere and cover rules; no blanket around-corners exception is added.','spell_source':'https://www.dndbeyond.com/spells/2618887-fireball','recharge':'Regain 1d6 + 1 expended charges at dawn, up to 7.','last_charge_risk':'After expending the last charge, roll 1d20: on a 1 the whole custom item is destroyed. Whether ornamented gems survive must be agreed before play; this fixture conservatively treats the complete item as destroyed.','source_vs_adaptation':'Casting package comes from the 2024 Wand; mounting it in a club and assigning whole-item Rare status are proposed homebrew decisions. No Excalibur sword/scabbard powers or melee +1 bonus are inherited.'}
 cosmetics=[{'name':'Custom blue-and-gold finish','cost_cp':500,'hours':8,'required_tools':['Painter’s Supplies'],'gameplay_changes':False},{'name':'Three decorative diamonds at 100 gp each, plus 20 gp of setting materials','cost_cp':32000,'hours':8,'weight_delta_lb':0.1,'pricing_basis':'Authored diamond appraisal and setting-material estimate; no hired-labor charge is included in this self-crafting example. Diamonds are ornamental, not Fireball spell components.','required_tools':['Jeweler’s Tools'],'gameplay_changes':False}]
 return compose(chassis,{'name':'Excalibur','source_url':'https://vault.hanover.edu/~battles/arthur/excalibur','selected_influence':'Arthurian name and visual motif only; not invulnerability, royal authority or automatic victory'},[module],cosmetics,'rare',True)
if __name__=='__main__':print(json.dumps(excalibur_club(),indent=2,ensure_ascii=False))
