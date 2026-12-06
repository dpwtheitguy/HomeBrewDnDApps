#!/usr/bin/env python3
"""Create a sourced planning corpus and construction-route probes, never live data.

Not an item importer. The outputs explicitly distinguish graph reachability,
source availability, native tabletop rules, conversion work and approval.
"""
import collections,csv,hashlib,importlib.util,json,re,sqlite3,tempfile
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/crafting-design-2026-11-26'
spec=importlib.util.spec_from_file_location('prototype',ROOT/'scripts/crafting_blueprint_prototype.py');proto=importlib.util.module_from_spec(spec);spec.loader.exec_module(proto)
SOURCES={
 'dnd-equipment':{'url':'https://www.dndbeyond.com/sources/dnd/br-2024/equipment','kind':'official2024rules'},
 'dnd-magic':{'url':'https://www.dndbeyond.com/sources/dnd/br-2024/magic-items','kind':'official2024rules'},
 'dnd-crafting-guide':{'url':'https://www.dndbeyond.com/posts/1836-help-your-players-get-crafty-with-the-2024-dungeon','kind':'official2024explanation'},
 'dnd-bastions':{'url':'https://www.dndbeyond.com/posts/1828-exploring-bastions-from-the-2024-dungeon-masters','kind':'official2024explanation'},
 'bg3-alchemy':{'url':'https://bg3.wiki/wiki/Alchemy','kind':'community-game-reference'},
 'bg3-combining':{'url':'https://bg3.wiki/wiki/Combining','kind':'community-game-reference'},
 'bg3-dyes':{'url':'https://bg3.wiki/wiki/Dyes','kind':'community-game-reference'},
 'design':{'url':None,'kind':'authored-design-proposal; not a published rule'}}

def key(name):return re.sub(r'\s*\([^)]*\)\s*','',name).casefold().strip()
def source_urls(row):
 urls=[x.get('url') for x in row.get('research_metadata',{}).get('source_refs',[])]
 urls+=[row.get('provenance',{}).get('permanent_url'),row.get('provenance',{}).get('source_url')]
 return list(dict.fromkeys(u for u in urls if isinstance(u,str) and u.startswith('https://')))
def route(id,kind,base_ref=None):
 variants={
 'potion':('Prepare a suitable vial and the approved ingredients','Extract/process the approved ingredients','Brew the specified effect; verify dose and expiry'),
 'scroll':('Prepare vellum, inks and writing implements','Resolve exact spell and level-specific scribing requirements','Scribe the selected spell; use the separate scroll schedule'),
 'ammunition':('Make the correct physical projectile, explicitly defining a single unit','Resolve projectile compatibility and magic consumption on hit','Enchant that projectile; do not silently price a whole mundane ammunition pack'),
 'weapon':('Fabricate the mundane weapon chassis','Resolve weapon handling, proficiency, mastery and added power triggers','Apply approved enchantment to that same physical weapon'),
 'armor':('Fabricate and fit the selected mundane armor suit','Resolve armor formula, training, stealth and enchantment exceptions','Enchant the suit without replacing its physical armor identity'),
 'ring':('Cast and finish the ring blank','Resolve attunement, activation and stacking restrictions','Enchant and finish the ring'),
 'wand':('Carve and finish the wand body','Resolve spells, daily preparation, charges, recharge and last-charge risk','Enchant the wand using the approved tool route'),
 'staff':('Make the staff body','Resolve spell and weapon-mode rules separately','Enchant the staff without inventing extra spell or weapon bonuses'),
 'rod':('Make the rod body','Resolve activation, target, uses and spell prerequisites','Enchant the rod'),
 'helmet':('Fabricate a suitable headpiece','Resolve wearing requirement, sensory effects and any armor-training interaction','Apply approved headpiece powers'),
 'gloves':('Make and fit the gloves','Resolve wearing both gloves, hand use and power triggers','Apply approved glove powers'),
 'boots':('Make and fit the footwear','Resolve movement modes, activation and wearing requirements','Apply approved footwear powers'),
 'amulet':('Make the pendant and chain','Resolve wearing, attunement and defensive/activation triggers','Apply approved amulet powers'),
 'cloak':('Weave and tailor the cloak','Resolve wearing and action-specific powers','Apply approved cloak powers'),
 'clothing':('Weave and tailor the garment','Resolve clothing versus armor and wearing restrictions','Apply approved garment powers')}
 shape,review,finish=variants.get(kind,('Fabricate the selected physical frame or container','Resolve complete powers, prerequisites, units and whole-item balance','Apply the approved effects and record the finished object'))
 nodes=[{'id':'obtain-raw','target_ref':id,'requires':[],'operation':'Acquire suitable raw materials; original named magic item is never an input.'},
 {'id':'make-base','target_ref':base_ref or id,'requires':['obtain-raw'],'operation':shape,'mundane_base_ref':base_ref},
 {'id':'prepare-powers','target_ref':id,'requires':['make-base'],'operation':review,'blocking_review_required':True},
 {'id':'enchant','target_ref':id,'requires':['prepare-powers'],'operation':finish},
 {'id':'finish','target_ref':id,'requires':['enchant'],'operation':'Record exactly one owned result, complete gameplay rules, appearance and source/change history.'}]
 proto.graph_check(nodes);return nodes

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 features=[]
 for n,(group,title,basis,gap,priority,src) in enumerate(json.loads((OUT/'features-source.json').read_text()),1):features.append({'id':f'F{n:02}','group':group,'feature':title,'basis':basis,'current_gap_and_acceptance_target':gap,'priority':priority,'source_ref':src,'source_url':SOURCES[src]['url'],'status':'proposed; not implemented'})
 assert len(features)==50
 with ZipFile(ROOT/'builds/shared-item-catalog-latest.zip') as z,tempfile.TemporaryDirectory() as td:
  manifest=json.loads(z.read('manifest.json'))
  with sqlite3.connect(z.extract(manifest['database'],td)) as db:records=[json.loads(raw) for raw, in db.execute('select data_json from items')]
 selected=[];seen=set()
 for row in records:
  if not row.get('magic') or re.search(r'\+\s*[123]',row['name']):continue
  stem=key(row['name'])
  if stem in seen:continue
  if not source_urls(row):continue
  seen.add(stem);selected.append(row)
 srd=[r for r in selected if r['source_id']=='open5e-srd-2024'];setting=[r for r in selected if r['source_id'] not in ['open5e-srd-2024','bg3-wiki']]
 bg3=[r for r in selected if r['source_id']=='bg3-wiki']
 # Round-robin by type and indexed initial avoids selecting onlyA-throughM.
 buckets=collections.defaultdict(list)
 for r in sorted(bg3,key=lambda r:r['name'].casefold()):buckets[(r['type'],r['name'][0].upper())].append(r)
 needed=975-len(srd)-len(setting);picked=[]
 while len(picked)<needed:
  for bucket in sorted(buckets):
   if buckets[bucket] and len(picked)<needed:picked.append(buckets[bucket].pop(0))
 catalog_rows=srd+setting+picked;assert len(catalog_rows)==975
 rows=[]
 current_pack=json.loads((ROOT/'catalog/crafting/crafting.json').read_text())
 craftable={i['catalog_item_id'] for rec in current_pack['recipes'] for out in rec['outputs'] for i in current_pack['items'] if i['id']==out['item_id'] and i['catalog_item_id']}
 for n,r in enumerate(catalog_rows,26):
  edition=r['ruleset'];is_srd=r['source_id']=='open5e-srd-2024';rarity=r.get('rarity');consumable=r.get('type') in ['potion','ammunition']
  schedule=None
  if is_srd and r.get('type')!='scroll' and rarity in proto.RARITY:schedule=proto.rarity_budget(rarity,consumable)
  sf=r.get('mechanics',{}).get('source_fields',{});base=sf.get('weapon') or sf.get('armor');base_ref=('open5e-srd-2024:'+base) if isinstance(base,str) else None
  status='native-tabletop-route-needs-item-specific-prerequisite-review' if is_srd else 'modern-conversion-and-budget-required'
  rows.append({'id':f'C{n:04}','name':r['name'],'family_key':key(r['name']),'origin_group':'D&D 2024 SRD' if is_srd else 'BG3' if r['source_id']=='bg3-wiki' else 'Published-setting-adaptation','origin_source_id':r['source_id'],'source_record_id':r['id'],'source_record_sha256':hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'source_urls':source_urls(r),'source_ruleset':edition,'source_rarity':rarity,'source_type':r['type'],'target_ruleset':'dnd-2024','target_rarity':rarity if is_srd else None,'native_rarity_schedule':schedule,'schedule_limit':'Rarity materials/time only, not a complete price or approval. Base chassis, spell preparation, exact consumable units, component availability and source exceptions still need review.','base_chassis_source_ref':base_ref,'source_attunement':r.get('requires_attunement'),'existing_recipe_in_crafttable':r['id'] in craftable,'source_verification_status':r.get('research_metadata',{}).get('verification_status'),'construction_route':route(r['id'],r['type'],base_ref),'construction_status':status,'playable_recipe_approved':False,'original_artifact_required':False,'proof_scope':'Acyclic construction-route candidate, not a verified recipe or completed conversion.'})
 myth_cache=json.loads((OUT/'myth-source-cache.json').read_text());assert len(myth_cache['name_presence'])==25 and all(myth_cache['name_presence'].values())
 for n,name in enumerate(myth_cache['name_presence'],1):
  rows.append({'id':f'C{n:04}','name':name,'family_key':name.casefold(),'origin_group':'Mythology-and-legend','origin_source_id':'mythological-object-index','source_record_id':None,'source_record_sha256':None,'source_urls':[myth_cache['url']]+(['https://vault.hanover.edu/~battles/arthur/excalibur'] if name=='Excalibur' else []),'source_ruleset':'mythology; no D&D rules implied','source_rarity':None,'source_type':'legendary-object-inspiration','target_ruleset':'dnd-2024','target_rarity':None,'native_rarity_schedule':None,'schedule_limit':'An inspired functional replica needs an explicit power design and whole-item budget. No claim to reproduce an authentic supernatural relic.','base_chassis_source_ref':None,'source_attunement':None,'existing_recipe_in_crafttable':False,'source_verification_status':'name located in cached secondary index; primary narrative not audited','construction_route':route(name,'replica'),'construction_status':'inspiration-attested-in-index; primary-tale-and-replica-design-review-required','playable_recipe_approved':False,'original_artifact_required':False,'proof_scope':'Index-level source discovery and acyclic construction-route candidate, not a complete mythological-source audit or playable item.'})
 rows.sort(key=lambda r:r['id']);assert len(rows)==1000 and len({r['family_key'] for r in rows})==1000
 for r in rows:assert r['source_urls'] and not r['original_artifact_required'];proto.graph_check(r['construction_route'])
 (OUT/'features-50.json').write_text(json.dumps({'reviewed_app_version':'0.6.0','date':'2026-11-26','source_refs':SOURCES,'features':features},indent=2,ensure_ascii=False)+'\n')
 (OUT/'magic-item-corpus-1000.json').write_text(json.dumps({'schema_version':1,'date':'2026-11-26','scope':'25 mythological/legendary objects and 975 existing sourced published-fantasy magic-item families. This is not 1000real historical artifacts, nor 1000 approved recipes.','deduplication':'Drop plain+1/+2/+3 profiles and collapse parenthetical chassis siblings into one family. Name-family deduplication is not a complete semantic effect-equivalence audit.','items':rows},indent=2,ensure_ascii=False)+'\n')
 for filename,data,fields in [('features-50.csv',features,['id','group','feature','basis','priority','current_gap_and_acceptance_target','source_url','status']),('magic-item-corpus-1000.csv',rows,['id','name','origin_group','origin_source_id','source_record_id','source_type','source_rarity','target_rarity','existing_recipe_in_crafttable','base_chassis_source_ref','construction_status','playable_recipe_approved','source_urls'])]:
  with (OUT/filename).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
   for row in data:w.writerow({k:json.dumps(row.get(k),ensure_ascii=False) if isinstance(row.get(k),(dict,list)) else row.get(k) for k in fields})
 example=proto.excalibur_club();(OUT/'excalibur-fireball-club-example.json').write_text(json.dumps(example,indent=2,ensure_ascii=False)+'\n')
 summary={'features':len(features),'corpus_items':len(rows),'origins':dict(collections.Counter(r['origin_group'] for r in rows)),'catalog_source_counts':dict(collections.Counter(r['origin_source_id'] for r in rows)),'acyclic_planning_paths':len(rows),'paths_with_blocking_reviews':len(rows),'playable_recipes_approved':0,'baseline_already_craftable_cases':sum(r['existing_recipe_in_crafttable'] for r in rows),'native_rarity_schedules_attached':sum(r['native_rarity_schedule'] is not None for r in rows),'example_total_gp':example['total_cost_cp']/100,'example_hours':example['solo_hours'],'live_app_changed':False,'limits':['This is a research/design corpus, not an app import or 1000 completed conversions.','BG3 rarities are not automatically D&D 2024 rarities.','Legendary/unique lore does not imply a published crafting recipe.','Construction graph pass does not prove balance, source completeness or item-specific prerequisites.']}
 (OUT/'research-summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n');print(json.dumps(summary,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
