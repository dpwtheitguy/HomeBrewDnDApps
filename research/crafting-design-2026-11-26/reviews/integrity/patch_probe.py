#!/usr/bin/env python3
import importlib.util,json,hashlib,sqlite3,tempfile,collections
from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('p',ROOT/'scripts/crafting_blueprint_prototype.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
example=p.excalibur_club();ch=example['chassis'];modules=example['power_packages'];cosmetics=example['cosmetics'];inspiration=example['inspiration']
checks={}
def call(name,change=None,approval=True):
 a,b,c=deepcopy(ch),deepcopy(modules),deepcopy(cosmetics)
 if change:change(a,b,c)
 try:
  out=p.compose(a,inspiration,b,c,'rare',approval);checks[name]={'accepted':True,'total_cost_cp':out['total_cost_cp'],'hours':out['solo_hours']}
 except Exception as e:checks[name]={'accepted':False,'error':str(e)}
call('valid_example')
call('negative_chassis_cost_and_hours',lambda a,b,c:a.update(raw_material_cp=-300000,craft_hours=-8))
call('string_chassis_cost',lambda a,b,c:a.update(raw_material_cp='5'))
call('boolean_chassis_hours',lambda a,b,c:a.update(craft_hours=True))
call('truthy_string_approval',approval='false')
call('truthy_string_complete_rules',lambda a,b,c:b[0].update(complete_rules='false'))
call('source_urls_string',lambda a,b,c:b[0].update(source_urls='not-a-url'))
call('negative_cosmetic',lambda a,b,c:c[0].update(cost_cp=-1))
call('gameplay_cosmetic',lambda a,b,c:c[0].update(gameplay_changes=True))
call('false_approval',approval=False)
call('duplicate_module',lambda a,b,c:b.append(deepcopy(b[0])))
call('spell_review_required',lambda a,b,c:b[0].update(requires_spell_review=True))
call('renamed_identical_module',lambda a,b,c:b.append(dict(deepcopy(b[0]),id='other-id')))
for name,nodes in [('cycle',[{'id':'a','requires':['b']},{'id':'b','requires':['a']}]),('unresolved',[{'id':'a','requires':['missing']}]),('duplicate',[{'id':'a','requires':[]},{'id':'a','requires':[]}]),('empty_graph',[]),('disconnected_graph',[{'id':'a','requires':[]},{'id':'b','requires':[]}])]:
 try:checks[name]={'accepted':p.graph_check(nodes)}
 except Exception as e:checks[name]={'accepted':False,'error':str(e)}
for kind,args in [('artifact',('artifact',)),('scroll',('rare',False,True)),('common_consumable',('common',True))]:
 try:checks[kind]={'accepted':True,'budget':p.rarity_budget(*args)}
 except Exception as e:checks[kind]={'accepted':False,'error':str(e)}
corpus=json.loads((ROOT/'research/crafting-design-2026-11-26/magic-item-corpus-1000.json').read_text())['items']
with ZipFile(ROOT/'builds/shared-item-catalog-latest.zip') as z,tempfile.TemporaryDirectory() as td:
 m=json.loads(z.read('manifest.json'))
 with sqlite3.connect(z.extract(m['database'],td)) as db:records={r['id']:r for raw, in db.execute('select data_json from items') for r in [json.loads(raw)]}
 checked=0;bad_hash=[];missing_base=[]
 for row in corpus:
  if row['source_record_id']:
   source=records[row['source_record_id']];actual=hashlib.sha256(json.dumps(source,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
   if actual!=row['source_record_sha256']:bad_hash.append(row['id'])
   checked+=1
  if row.get('base_chassis_source_ref') and row['base_chassis_source_ref'] not in records:missing_base.append(row['id'])
checks['corpus']={'count':len(corpus),'unique_family_keys':len({r['family_key'] for r in corpus}),'source_hashes_checked':checked,'bad_hashes':bad_hash,'unresolved_mundane_base_refs':missing_base,'approved_recipes':sum(r['playable_recipe_approved'] for r in corpus),'all_routes_contain_blocking_review':all(any(n.get('blocking_review_required') for n in r['construction_route']) for r in corpus),'native_schedule_count':sum(r['native_rarity_schedule'] is not None for r in corpus),'null_schedule_count':sum(r['native_rarity_schedule'] is None for r in corpus),'source_counts':dict(collections.Counter(r['origin_group'] for r in corpus))}
checks['example_arithmetic']={'cost_lines_cp':[r['cost_cp'] for r in example['cost_lines']],'sum_matches':sum(r['cost_cp'] for r in example['cost_lines'])==example['total_cost_cp'],'work_sum_matches':sum(n['hours'] for n in example['graph'])==example['solo_hours'],'actual_total_gp':example['total_cost_cp']/100,'actual_hours':example['solo_hours']}
Path(__file__).with_name('patch-probe-results.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False)+'\n');print(json.dumps(checks,indent=2,ensure_ascii=False))
