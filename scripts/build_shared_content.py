#!/usr/bin/env python3
"""Build one deterministic, read-only content database for every Kahn app.

The source archive and authoring JSON remain unchanged. Both APKs must package
this exact output rather than rebuilding their own catalog projections. Mutable
player state is deliberately excluded. Native installers validate the OUTER
content-manifest.json: a database cannot include its own final byte digest.
"""
import argparse,hashlib,importlib.util,json,os,sqlite3,sys,tempfile,zipfile
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCHEMA=ROOT/'shared/content/schema.sql'
UNITS={'each','50-ft length','gp of materials'}

def sha(data):return hashlib.sha256(data).hexdigest()
def encoded(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def load_module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def source_rarity_mode(rarity):
 if isinstance(rarity,str)and rarity.strip().casefold()=='varies':return 'varies'
 return 'single'if rarity else'unspecified'

def validate_pack(pack,records,icons):
 """Reuse onboarding validation, then enforce cross-app identity/unit contracts."""
 validator=load_module('shared_content_crafting_validator',ROOT/'scripts/validate_crafting.py')
 validator.validate_data(pack,set(records),icons)
 seen=set()
 for row in pack['items']:
  if row['unit']not in UNITS:raise ValueError('Unsupported declared crafting unit: '+row['id'])
  for field in ['price_cp','source_value_cp']:
   value=row.get(field)
   if value is not None and(type(value)is not int or value<0):raise ValueError('Invalid exact copper value: '+row['id'])
  canonical=row['catalog_item_id']
  if canonical:
   if canonical in seen:raise ValueError('Duplicate catalog mapping: '+canonical)
   seen.add(canonical)
   if records[canonical]['ruleset']!=row['ruleset']:raise ValueError('Cross-ruleset catalog mapping: '+row['id'])
 for recipe in pack['recipes']:
  for component in recipe['inputs']+recipe['outputs']:
   if component.get('tag'):
    matches=[item for item in pack['items']if item['ruleset']==recipe['ruleset']and component['tag']in item['tags']]
    if len({item['unit']for item in matches})!=1:raise ValueError('Wildcard component has ambiguous units: '+recipe['id'])

def documents_from_inputs(archive,pack_bytes,merchants_bytes,clarifications_bytes,cards_bytes,base_hash):
 source_manifest=json.loads(archive.read('manifest.json'))
 legacy=dict(source_manifest,upstream_database_sha256=source_manifest['files'][source_manifest['database']]['sha256'],prepared_base_database_sha256=base_hash,database_storage='shared-content',shared_content_manifest='content-manifest.json')
 docs={'manifest.json':encoded(legacy),'source-catalog-manifest.json':archive.read('manifest.json').decode(),
       'sources.json':archive.read('catalog/sources.json').decode(),'entities.json':archive.read('catalog/taxonomy/entities.json').decode(),
       'web/crafting.json':pack_bytes.decode(),'web/crafting-recipes.json':pack_bytes.decode(),
       'web/item-details.json':cards_bytes.decode(),'web/merchants.json':merchants_bytes.decode(),
       'web/item-clarifications.json':clarifications_bytes.decode(),
       'web/image-credits.json':archive.read('catalog/images/manifest.json').decode()}
 for name in sorted(archive.namelist()):
  if name.startswith('catalog/supplements/')and name.endswith('.json'):docs['web/'+Path(name).name]=archive.read(name).decode()
  elif name.startswith('catalog/images/types/')and name.endswith('.svg'):
   docs['web/'+name.removeprefix('catalog/')]=archive.read(name).decode()
  elif name.startswith('catalog/licenses/'):
   docs['credits/'+Path(name).name]=archive.read(name).decode()
 docs['credits/manifest.json']=archive.read('catalog/images/manifest.json').decode()
 pack=json.loads(pack_bytes)
 docs['web/content-manifest.json']=encoded({'content_version':pack['content_version'],'sha256':sha(pack_bytes)})
 return docs

def insert_normalized(db,pack,records,sources,taxonomy,directory,prices,variants):
 db.executemany('INSERT INTO content_sources VALUES (?,?)',[(row['id'],encoded(row))for row in sorted(sources,key=lambda r:r['id'])])
 entities=sorted(taxonomy['entities'],key=lambda r:r['id'])
 entity_ids={r['id']for r in entities};referenced=entity_ids|{parent for r in entities for parent in r.get('parent_ids',[])}|{a['entity_id']for item in records.values()for a in item.get('associations',[])}
 db.executemany('INSERT INTO content_entity_references VALUES (?,?)',[(id,int(id in entity_ids))for id in sorted(referenced)])
 db.executemany('INSERT INTO content_entities VALUES (?,?,?,?)',[(r['id'],r['kind'],r['label'],encoded(r))for r in entities])
 db.executemany('INSERT INTO content_entity_parents VALUES (?,?)',[(r['id'],parent)for r in entities for parent in sorted(r.get('parent_ids',[]))])
 for id,item in sorted(records.items()):
  for row in sorted(item.get('associations',[]),key=lambda r:(r['entity_id'],r['role'])):
   db.execute('INSERT OR IGNORE INTO content_item_entities VALUES (?,?,?)',(id,row['entity_id'],row['role']))
  for i,row in enumerate(item.get('research_metadata',{}).get('source_refs',[])):
   db.execute('INSERT INTO content_source_references VALUES (?,?,?,?)',(id,i,row['url'],encoded(row)))
  cp=int(Decimal(prices['records'][id]['base_cost_gp'])*100)
  db.execute('INSERT INTO content_item_values VALUES (?,?,?,?,?,?,?,?,?,?,?)',(id,item['ruleset'],'source-defined','reference_value',cp,cp,cp,'source-catalog-guide-reference',encoded(prices['records'][id]),'magical'if 'magic'in item.get('tags',[])else'mundane'if 'mundane'in item.get('tags',[])else'unspecified',source_rarity_mode(item.get('rarity'))))
 crafting={r['id']:r for r in pack['items']}
 for r in sorted(pack['items'],key=lambda r:r['id']):
  source=r.get('source_value_cp');effective=source if source is not None else r['price_cp']
  db.execute('INSERT INTO content_crafting_items VALUES (?,?,?,?,?,?,?,?,?,?,?)',(r['id'],r['catalog_item_id'],r['name'],r['ruleset'],r['unit'],r['source_url'],source,r['price_cp'],effective,r['price_basis'],encoded(r)))
  if r['catalog_item_id']:
   db.execute('INSERT INTO content_item_mappings VALUES (?,?,?,?,?)',(r['id'],r['catalog_item_id'],r['ruleset'],r['unit'],r.get('unit_note','')))
   db.execute('UPDATE content_item_values SET unit=?,effective_value_cp=?,min_value_cp=?,max_value_cp=?,basis=? WHERE item_id=?',(r['unit'],effective,effective,effective,'published-source-value'if source is not None else'explicit-crafting-guide-appraisal',r['catalog_item_id']))
 for r in sorted(pack['processes'],key=lambda r:r['id']):db.execute('INSERT INTO content_processes VALUES (?,?,?)',(r['id'],r['duration_hours'],encoded(r)))
 for r in sorted(pack['recipes'],key=lambda r:r['id']):
  db.execute('INSERT INTO content_recipes VALUES (?,?,?,?,?,?,?,?,?,?)',(r['id'],r['name'],r['ruleset'],r['version'],r['process_id'],r['category'],int(r.get('physical_materials_required',False)),r['source_url'],r.get('changes',''),encoded(r)))
  for role,field in [('input','inputs'),('output','outputs')]:
   for i,c in enumerate(r[field]):
    matches=[crafting[c['item_id']]]if c.get('item_id')else[v for v in crafting.values()if v['ruleset']==r['ruleset']and c['tag']in v['tags']]
    unit=matches[0]['unit']
    db.execute('INSERT INTO content_recipe_components VALUES (?,?,?,?,?,?,?,?,?)',(r['id'],role,i,c.get('item_id'),c.get('tag'),c['quantity'],r['ruleset'],unit,r['source_url']))
  for i,requirement in enumerate(r['requirements']):db.execute('INSERT INTO content_recipe_requirements VALUES (?,?,?,?)',(r['id'],i,'declared-recipe-requirement',requirement))
 for kind,key,parent in [('setting','settings',None),('region','regions','setting_id'),('settlement','settlements','region_id')]:
  for r in sorted(directory[key],key=lambda r:r['id']):db.execute('INSERT INTO content_locations VALUES (?,?,?,?)',(r['id'],kind,r.get(parent)or None if parent else None,encoded(r)))
 for r in sorted(directory['merchants'],key=lambda r:r['id']):db.execute('INSERT INTO content_merchants VALUES (?,?,?,?,?)',(r['id'],r.get('setting_id')or None,r.get('region_id')or None,r.get('settlement_id')or None,encoded(r)))
 merchants={m['crafttable_shop_id']:m['id']for m in directory['merchants']if m.get('crafttable_shop_id')}
 for r in sorted(pack['shops'],key=lambda r:r['id']):db.execute('INSERT INTO content_shops VALUES (?,?,?,?,?)',(r['id'],r['name'],r['region'],merchants.get(r['id']),encoded(r)))
 for r in sorted(pack.get('modifications',[]),key=lambda r:r['id']):db.execute('INSERT INTO content_modifications VALUES (?,?)',(r['id'],encoded(r)))
 # Optional explicitly authored variant definitions. Never inferred from names.
 for r in variants:
  db.execute('INSERT INTO item_variants VALUES (?,?,?,?,?,?,?,?,?)',(r['id'],r['parent_item_id'],r['ruleset'],r['rarity'],encoded(r['profile']),r['value_cp'],r['valuation_basis'],encoded(r['source_refs']),r['name']))
 for parent in sorted({r['parent_item_id']for r in variants}):
  values=[r['value_cp']for r in variants if r['parent_item_id']==parent and r['value_cp']is not None]
  db.execute("UPDATE content_item_values SET quote_status='requires_variant',effective_value_cp=NULL,min_value_cp=?,max_value_cp=?,basis='explicit-authored-variant-guide-estimates',magic_status='magical',rarity_mode='varies' WHERE item_id=?",(min(values),max(values),parent))
  db.execute("UPDATE item_cards SET price_copper=NULL,buy_copper=NULL,rarity='Varies',rarity_key='varies' WHERE id=?",(parent,))
 # Price/budget indices follow the same universal guide reference as shops.
 # Preserve original source/economy price_json, including legacy buy/sell facts.
 db.execute('UPDATE item_cards SET price_copper=(SELECT effective_value_cp FROM content_item_values v WHERE v.item_id=item_cards.id),buy_copper=(SELECT effective_value_cp FROM content_item_values v WHERE v.item_id=item_cards.id)')
 # A source-declared variable rarity remains variable even without child onboarding.
 db.execute("UPDATE item_cards SET rarity='Varies',rarity_key='varies' WHERE id IN (SELECT item_id FROM content_item_values WHERE rarity_mode='varies')")
 domains=[('items','implemented','Canonical item definitions; owned instances remain in app saves.'),('crafting','implemented','Versioned recipes, process steps, units and explicit prerequisites.'),('sources','implemented','Original transcriptions and pinned source references are preserved separately from clarifications.'),('pricing','implemented','Source values and appraisals remain distinct; variant families require a concrete choice.'),('characters','extension-seam','Future class, species, background, feat and proficiency contracts; no character engine is claimed.'),('effects','extension-seam','Future structured effects, actions, conditions, spells, recharge and encounter resource contracts; source-specific mechanics remain in canonical item JSON.'),('campaigns','implemented','Taxonomy, cultural associations and merchant locations; no automatic equivalence by name.'),('ownership','excluded','Never store player inventories, notes, projects, receipts or custom instances in content.')]
 db.executemany('INSERT INTO content_domains VALUES (?,?,?)',domains)

def validate_database(path):
 """Check the normalized database against its canonical source documents.

 SQLite foreign keys alone cannot express ruleset, unit, guide-value or exact
 document/projection agreement. Enforce those semantic contracts before a pack
 can be published or reused from cache.
 """
 def fail(message):raise ValueError(message)
 def equal(actual,expected,label):
  if actual!=expected:fail(label+' differs from canonical content')
 def integer(value,label,minimum=0):
  if type(value)is not int or value<minimum:fail(label+' must be an integer >= '+str(minimum))
 def index(rows,label):
  result={}
  for row in rows:
   if not isinstance(row,dict)or not isinstance(row.get('id'),str)or not row['id']:fail(label+' has an invalid identity')
   if row['id']in result:fail(label+' has a duplicate identity: '+row['id'])
   result[row['id']]=row
  return result
 def copper(price,label):
  try:value=Decimal(str(price))*100
  except Exception:fail(label+' has an invalid price')
  if not value.is_finite()or value<0 or value!=value.to_integral_value():fail(label+' is not an exact nonnegative copper amount')
  return int(value)
 with sqlite3.connect('file:'+str(path.resolve())+'?mode=ro',uri=True)as db:
  db.row_factory=sqlite3.Row
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':fail('Shared database integrity check failed')
  failures=db.execute('PRAGMA foreign_key_check').fetchall()
  if failures:fail('Shared database foreign keys failed: '+str([tuple(r)for r in failures[:5]]))
  docs={}
  for name,payload,digest in db.execute('SELECT path,payload,sha256 FROM content_documents'):
   if sha(payload.encode())!=digest:fail('Document digest mismatch: '+name)
   docs[name]=payload
  def document(name):
   if name not in docs:fail('Missing canonical document: '+name)
   try:return json.loads(docs[name])
   except(ValueError,TypeError):fail('Invalid canonical JSON document: '+name)
  def table(name):return [dict(row)for row in db.execute('SELECT * FROM '+name)]
  def definitions(name,label):
   rows=table(name);values=index([json.loads(row['definition_json'])for row in rows],label)
   equal({row['id']for row in rows},set(values),label+' SQL/JSON identities')
   return {row['id']:row for row in rows},values
  records={row['id']:json.loads(row['data_json'])for row in table('items')}
  pack=document('web/crafting.json')
  # Coherent projections are insufficient: the runtime also requires the
  # authoring contract (integer work time, outputs, complete modifications,
  # dependency graph, tools and source-backed item forms). Apply the same gate
  # on imported/cached databases that build() uses on fresh authoring input.
  icons={Path(name).stem for name in docs if name.startswith('web/images/types/')and name.endswith('.svg')}
  validate_pack(pack,records,icons)
  equal(docs['web/crafting.json'],docs.get('web/crafting-recipes.json'),'Crafting document aliases')
  for key in ['items','recipes','processes','shops']:
   if not isinstance(pack.get(key),list):fail('Crafting document has invalid '+key)
  source_items=index(pack['items'],'Crafting items');recipes=index(pack['recipes'],'Recipes');processes=index(pack['processes'],'Processes');shops=index(pack['shops'],'Shops')
  normalized_items,item_definitions=definitions('content_crafting_items','Crafting items')
  equal(item_definitions,source_items,'Crafting item definitions')
  normalized_processes,process_definitions=definitions('content_processes','Processes');equal(process_definitions,processes,'Process definitions')
  normalized_recipes,recipe_definitions=definitions('content_recipes','Recipes');equal(recipe_definitions,recipes,'Recipe definitions')
  normalized_shops,shop_definitions=definitions('content_shops','Shops');equal(shop_definitions,shops,'Shop definitions')
  expected_mappings={}
  for id,item in source_items.items():
   integer(item['price_cp'],id+' appraisal')
   if item.get('source_value_cp')is not None:integer(item['source_value_cp'],id+' source value')
   if item['unit']not in UNITS:fail('Unsupported declared crafting unit: '+id)
   effective=item['source_value_cp']if item.get('source_value_cp')is not None else item['price_cp']
   row=normalized_items[id]
   for field in ['name','ruleset','unit','source_url','catalog_item_id','price_basis']:equal(row[field],item[field],id+' '+field)
   equal(row['source_value_cp'],item.get('source_value_cp'),id+' source value')
   equal(row['appraisal_value_cp'],item['price_cp'],id+' appraisal')
   equal(row['effective_value_cp'],effective,id+' effective value')
   if item['catalog_item_id']:
    canonical=item['catalog_item_id']
    if canonical not in records:fail('Missing mapped catalog identity: '+canonical)
    equal(item['ruleset'],records[canonical]['ruleset'],id+' mapping ruleset')
    expected_mappings[id]=(canonical,item['ruleset'],item['unit'],item.get('unit_note',''))
  mappings={row['crafting_item_id']:(row['catalog_item_id'],row['ruleset'],row['unit'],row['unit_note'])for row in table('content_item_mappings')}
  equal(mappings,expected_mappings,'Mapping identities/rulesets/units')
  for id,process in processes.items():equal(normalized_processes[id]['duration_hours'],process['duration_hours'],id+' duration')
  expected_components=[];expected_requirements=[]
  for id,recipe in recipes.items():
   row=normalized_recipes[id]
   for field in ['name','ruleset','version','process_id','category','source_url']:equal(row[field],recipe[field],id+' '+field)
   equal(row['physical_materials_required'],int(recipe.get('physical_materials_required',False)),id+' physical-material gate')
   equal(row['changes'],recipe.get('changes',''),id+' conversion notes')
   if recipe['process_id']not in processes:fail('Missing recipe process: '+id)
   for role,field in [('input','inputs'),('output','outputs')]:
    for ordinal,component in enumerate(recipe[field]):
     integer(component['quantity'],id+' component quantity',1)
     if component.get('item_id'):
      if component['item_id']not in source_items:fail('Missing component item: '+id)
      matches=[source_items[component['item_id']]]
     else:matches=[item for item in source_items.values()if item['ruleset']==recipe['ruleset']and component.get('tag')in item['tags']]
     if not matches or any(item['ruleset']!=recipe['ruleset']for item in matches):fail('Recipe component ruleset mismatch: '+id)
     units={item['unit']for item in matches}
     if len(units)!=1:fail('Recipe component units are ambiguous: '+id)
     expected_components.append((id,role,ordinal,component.get('item_id'),component.get('tag'),component['quantity'],recipe['ruleset'],next(iter(units)),recipe['source_url']))
   expected_requirements.extend((id,i,'declared-recipe-requirement',value)for i,value in enumerate(recipe['requirements']))
  component_columns=['recipe_id','role','ordinal','crafting_item_id','tag','quantity','ruleset','unit','source_url']
  actual_components=[tuple(row[key]for key in component_columns)for row in table('content_recipe_components')]
  equal(sorted(actual_components,key=lambda r:r[:3]),sorted(expected_components,key=lambda r:r[:3]),'Recipe component projection')
  requirement_columns=['recipe_id','ordinal','requirement_kind','requirement_text']
  equal(sorted(tuple(row[key]for key in requirement_columns)for row in table('content_recipe_requirements')),sorted(expected_requirements),'Recipe prerequisite projection')
  directory=document('web/merchants.json');merchant_rows,merchant_definitions=definitions('content_merchants','Merchants')
  equal(merchant_definitions,index(directory['merchants'],'Merchants'),'Merchant definitions')
  for id,merchant in merchant_definitions.items():
   for field in ['setting_id','region_id','settlement_id']:equal(merchant_rows[id][field],merchant.get(field)or None,id+' merchant '+field)
  location_rows,location_definitions=definitions('content_locations','Locations')
  expected_locations={}
  for kind,key,parent_key in [('setting','settings',None),('region','regions','setting_id'),('settlement','settlements','region_id')]:
   for location in directory[key]:
    expected_locations[location['id']]=location
    equal(location_rows[location['id']]['kind'],kind,location['id']+' location kind')
    equal(location_rows[location['id']]['parent_id'],location.get(parent_key)or None if parent_key else None,location['id']+' location parent')
  equal(location_definitions,expected_locations,'Location definitions')
  linked_merchants={row['crafttable_shop_id']:row['id']for row in directory['merchants']if row.get('crafttable_shop_id')}
  for id,shop in shops.items():
   equal(normalized_shops[id]['name'],shop['name'],id+' shop name');equal(normalized_shops[id]['region_label'],shop['region'],id+' shop region');equal(normalized_shops[id]['merchant_id'],linked_merchants.get(id),id+' merchant link')
  _,modification_definitions=definitions('content_modifications','Modifications');equal(modification_definitions,index(pack.get('modifications',[]),'Modifications'),'Modification definitions')
  source_rows,source_definitions=definitions('content_sources','Sources');equal(source_definitions,index(document('sources.json'),'Sources'),'Source definitions')
  source_columns=['item_id','ordinal','source_url','reference_json']
  expected_refs=[(id,ordinal,row['url'],encoded(row))for id,record in records.items()for ordinal,row in enumerate(record.get('research_metadata',{}).get('source_refs',[]))]
  equal(sorted(tuple(row[key]for key in source_columns)for row in table('content_source_references')),sorted(expected_refs),'Pinned source reference projection')
  cards=document('web/item-details.json')['items']
  expected_cards={item['catalog_item_id']or item['id']for item in source_items.values()if item['catalog_item_id']or item.get('offline_card')}
  equal(set(cards),expected_cards,'Offline card identities')
  for id,card in cards.items():
   source=records[id]if id in records else source_items[id]
   equal(card['name'],source['name'],id+' card name');equal(card['ruleset'],source['ruleset'],id+' card ruleset')
   if not card.get('sections'):fail('Offline card is empty: '+id)
  variant_doc=document('web/item-variants.json')if 'web/item-variants.json'in docs else{'families':{}}
  declared_variants={};families=variant_doc.get('families',{})
  if families:
   for parent,family in families.items():
    if parent not in records:fail('Missing variant parent: '+parent)
    if family.get('ruleset')!=records[parent]['ruleset']:fail('Variant family ruleset differs from parent: '+parent)
    for child in family['variants']:
     if child.get('parent_item_id')!=parent:fail('Variant parent differs from family key: '+child.get('id',''))
     if child['id']in declared_variants:fail('Duplicate variant identity: '+child['id'])
     declared_variants[child['id']]=dict(child,value_cp=child.get('guide_value_cp',child.get('value_cp')),source_refs=child.get('source_refs',family.get('source_refs',[])),valuation_basis=child.get('valuation_basis',child.get('guide_value_basis','source-backed variant guide estimate')))
  else:declared_variants=index(variant_doc.get('variants',variant_doc.get('records',[])),'Variants')
  actual_variants={row['id']:row for row in table('item_variants')};equal(set(actual_variants),set(declared_variants),'Variant identities')
  for id,declared in declared_variants.items():
   parent=declared['parent_item_id']
   if parent not in records or declared['ruleset']!=records[parent]['ruleset']:fail('Variant-parent ruleset mismatch: '+id)
   value=declared.get('value_cp',declared.get('guide_value_cp'))
   if value is not None:integer(value,id+' guide value')
   row=actual_variants[id]
   for field in ['parent_item_id','ruleset','rarity','name','valuation_basis']:equal(row[field],declared[field],id+' '+field)
   if not isinstance(declared.get('profile'),dict)or not declared['profile']:fail('Variant profile is empty: '+id)
   equal(row['value_cp'],value,id+' variant value');equal(json.loads(row['profile_json']),declared['profile'],id+' variant profile');equal(json.loads(row['source_refs_json']),declared.get('source_refs',[]),id+' variant source references')
   if not declared.get('source_refs'):fail('Variant has no source references: '+id)
  prices=document('web/item-prices.json')['records'];values={row['item_id']:row for row in table('content_item_values')};equal(set(values),set(records),'Item value identities')
  source_price_rows={row['item_id']:json.loads(row['price_json'])for row in table('item_prices')}
  equal(set(source_price_rows),set(records),'Preserved price row identities')
  for id in records:
   for key,value in prices[id].items():equal(source_price_rows[id].get(key),value,id+' preserved price '+key)
  by_catalog={item['catalog_item_id']:item for item in source_items.values()if item['catalog_item_id']}
  indexed={row['id']:row for row in table('item_cards')}
  family_ids={row['parent_item_id']for row in declared_variants.values()}
  for id,record in records.items():
   value=values[id];equal(value['ruleset'],record['ruleset'],id+' price ruleset');equal(json.loads(value['source_price_json']),prices[id],id+' preserved source-price metadata')
   if id in family_ids:
    choices=[child.get('value_cp',child.get('guide_value_cp'))for child in declared_variants.values()if child['parent_item_id']==id]
    concrete=[amount for amount in choices if amount is not None]
    if not concrete:fail('Variant family has no concrete guide values: '+id)
    equal((value['quote_status'],value['effective_value_cp'],value['min_value_cp'],value['max_value_cp']),('requires_variant',None,min(concrete),max(concrete)),id+' variant-family quote')
    family=families.get(id,{})
    if family:
     equal(family.get('quote_status'),'requires_variant',id+' declared family quote status')
     equal(family.get('effective_scalar_value_cp'),None,id+' declared family scalar quote')
     equal((family.get('guide_value_min_cp'),family.get('guide_value_max_cp')),(min(concrete),max(concrete)),id+' declared family range')
    if family.get('magic_status'):equal(value['magic_status'],family['magic_status'],id+' effective magic classification')
    if family.get('rarity_mode'):equal(value['rarity_mode'],family['rarity_mode'],id+' effective rarity mode')
   else:
    equal(value['rarity_mode'],source_rarity_mode(record.get('rarity')),id+' source rarity mode')
    item=by_catalog.get(id)
    expected=item['source_value_cp']if item and item.get('source_value_cp')is not None else item['price_cp']if item else copper(prices[id]['base_cost_gp'],id)
    equal((value['quote_status'],value['effective_value_cp'],value['min_value_cp'],value['max_value_cp']),('reference_value',expected,expected,expected),id+' source-first reference value')
    equal(value['unit'],item['unit']if item else'source-defined',id+' price unit')
   equal((indexed[id]['price_copper'],indexed[id]['buy_copper']),(value['effective_value_cp'],value['effective_value_cp']),id+' universal guide price index')
   expected_rarity='Varies'if value['rarity_mode']=='varies'else record.get('rarity')
   expected_key=(expected_rarity or'').strip().lower().replace(' ','-')or None
   equal(indexed[id]['rarity'],expected_rarity,id+' effective card rarity')
   equal(indexed[id]['rarity_key'],expected_key,id+' effective rarity filter index')
  tags={}
  for id,tag in db.execute('SELECT item_id,tag FROM effective_tags'):tags.setdefault(id,set()).add(tag)
  for id,record in records.items():
   expected=set(record['tags'])
   if values[id]['magic_status']=='magical':expected.discard('mundane');expected.add('magic')
   equal(tags.get(id,set()),expected,id+' effective tags')
  taxonomy=document('entities.json');entities=index(taxonomy['entities'],'Taxonomy')
  actual_entities={row['id']:json.loads(row['definition_json'])for row in table('content_entities')};equal(actual_entities,entities,'Taxonomy definitions')
  for row in table('content_entities'):
   for field in ['kind','label']:equal(row[field],entities[row['id']][field],row['id']+' taxonomy '+field)
  expected_parents={(row['id'],parent)for row in entities.values()for parent in row.get('parent_ids',[])}
  equal({(row['child_id'],row['parent_id'])for row in table('content_entity_parents')},expected_parents,'Taxonomy parents')
  availability={row['id']:row['definition_available']for row in table('content_entity_references')}
  for id,available in availability.items():equal(bool(available),id in entities,id+' taxonomy availability')
  counts={name:db.execute('SELECT COUNT(*) FROM '+name_table).fetchone()[0]for name,name_table in [('items','items'),('crafting_items','content_crafting_items'),('mappings','content_item_mappings'),('recipes','content_recipes'),('processes','content_processes'),('shops','content_shops'),('merchants','content_merchants'),('documents','content_documents'),('variants','item_variants')]}
  counts['offline_cards']=len(cards);counts['unresolved_entity_refs']=sum(not value for value in availability.values())
 return counts


def resolve_taxonomy(source,canonical_path):
 """Resolve only a missing parent closure from explicit canonical records."""
 source=json.loads(encoded(source));registry={r['id']:r for r in json.loads(Path(canonical_path).read_text())['entities']};known={r['id']for r in source['entities']};resolved=[]
 while True:
  missing=sorted({parent for r in source['entities']for parent in r.get('parent_ids',[])if parent not in known})
  additions=[registry[id]for id in missing if id in registry]
  if not additions:break
  for row in additions:
   source['entities'].append(row);known.add(row['id']);resolved.append({'id':row['id'],'source':'catalog/taxonomy/entities.json','record_sha256':sha(encoded(row).encode())})
 return source,resolved

def input_hashes(archive_path,pack_bytes,merchant_bytes,clarification_bytes,variants_doc):
 return {'archive_sha256':sha(archive_path.read_bytes()),'crafting_sha256':sha(pack_bytes),'merchants_sha256':sha(merchant_bytes),'clarifications_sha256':sha(clarification_bytes),'schema_sha256':sha(SCHEMA.read_bytes()),'builder_sha256':sha(Path(__file__).read_bytes()),'card_builder_sha256':sha((ROOT/'scripts/build_crafting_details.py').read_bytes()),'search_builder_sha256':sha((ROOT/'apps/arms-and-equipment/build_search.py').read_bytes()),'variants_sha256':sha(encoded(variants_doc).encode()),'canonical_taxonomy_sha256':sha((ROOT/'catalog/taxonomy/entities.json').read_bytes())}

def cached_manifest(output,inputs):
 try:
  manifest=json.loads((output/'content-manifest.json').read_text())
  if manifest['inputs']!=inputs:return None
  payload=(output/'kahns-content.db').read_bytes()
  if len(payload)!=manifest['bytes']or sha(payload)!=manifest['database_sha256']:return None
  validate_database(output/'kahns-content.db')
  with zipfile.ZipFile(output/'kahns-content.zip')as package:
   if sorted(package.namelist())!=['content-manifest.json','kahns-content.db']:return None
   if package.read('kahns-content.db')!=payload or package.read('content-manifest.json')!=(output/'content-manifest.json').read_bytes():return None
  return manifest
 except (OSError,KeyError,ValueError,sqlite3.Error,zipfile.BadZipFile):return None

def build(archive_path,output,crafting_path=None,merchants_path=None,clarifications_path=None,variants_path=None,if_current=False):
 archive_path=Path(archive_path);output=Path(output);output.mkdir(parents=True,exist_ok=True)
 crafting_path=Path(crafting_path or ROOT/'catalog/crafting/crafting.json');merchants_path=Path(merchants_path or ROOT/'catalog/merchants/directory.json');clarifications_path=Path(clarifications_path or ROOT/'shared/crafting/item-clarifications.json');variants_path=Path(variants_path or ROOT/'shared/content/item-variants.json')
 pack_bytes=crafting_path.read_bytes();merchant_bytes=merchants_path.read_bytes();clarification_bytes=clarifications_path.read_bytes();pack=json.loads(pack_bytes)
 variants_doc=json.loads(variants_path.read_text())if variants_path.exists()else{'variants':[]}
 variants=[dict(r,value_cp=r.get('guide_value_cp',r.get('value_cp')),source_refs=r.get('source_refs',family.get('source_refs',[])),valuation_basis=r.get('valuation_basis',r.get('guide_value_basis','source-backed variant guide estimate')))for family in variants_doc.get('families',{}).values()for r in family['variants']]if 'families'in variants_doc else variants_doc.get('variants',variants_doc.get('records',[]))
 if not isinstance(variants,list):raise ValueError('Variant registry must be an explicit list')
 if if_current:
  cached=cached_manifest(output,input_hashes(archive_path,pack_bytes,merchant_bytes,clarification_bytes,variants_doc))
  if cached is not None:return cached
 builder=load_module('shared_content_card_builder',ROOT/'scripts/build_crafting_details.py')
 search=load_module('shared_content_search_builder',ROOT/'apps/arms-and-equipment/build_search.py')
 with tempfile.TemporaryDirectory(prefix='kahns-content-')as td,zipfile.ZipFile(archive_path)as archive:
  td=Path(td);source_manifest=json.loads(archive.read('manifest.json'))
  for name,meta in source_manifest['files'].items():
   payload=archive.read(name)
   if sha(payload)!=meta['sha256']:raise ValueError('Source archive digest mismatch: '+name)
  base=td/'kahns-content.db';base.write_bytes(archive.read(source_manifest['database']))
  with sqlite3.connect(base)as db:records={id:json.loads(data)for id,data in db.execute('SELECT id,data_json FROM items')}
  icons={Path(name).stem for name in archive.namelist()if name.startswith('catalog/images/types/')}
  validate_pack(pack,records,icons)
  if pack['source_catalog_version']!=source_manifest['content_version']:raise ValueError('Crafting source catalog version differs')
  prices=json.loads(archive.read('catalog/supplements/item-prices.json'));search.prepare(base,prices);base_hash=sha(base.read_bytes())
  builder.ITEM_CLARIFICATIONS=json.loads(clarification_bytes)
  cards_path=td/'cards.json';builder.build(archive_path,pack,cards_path)
  docs=documents_from_inputs(archive,pack_bytes,merchant_bytes,clarification_bytes,cards_path.read_bytes(),base_hash)
  if variants:docs['web/item-variants.json']=encoded(variants_doc)
  source_taxonomy=json.loads(docs['entities.json']);docs['source-taxonomy.json']=docs['entities.json']
  effective_taxonomy,resolved=resolve_taxonomy(source_taxonomy,ROOT/'catalog/taxonomy/entities.json')
  docs['entities.json']=encoded(effective_taxonomy)
  inputs=input_hashes(archive_path,pack_bytes,merchant_bytes,clarification_bytes,variants_doc)
  fingerprint=sha(encoded(inputs).encode());version='1.'+fingerprint[:24]
  with sqlite3.connect(base)as db:
   db.executescript(SCHEMA.read_text());db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA user_version=1')
   db.executemany('INSERT INTO content_documents VALUES (?,?,?)',[(path,payload,sha(payload.encode()))for path,payload in sorted(docs.items())])
   db.executemany('INSERT INTO content_assets VALUES (?,?,?)',[(path,'image/svg+xml',sha(payload.encode()))for path,payload in sorted(docs.items())if path.endswith('.svg')])
   metadata={'schema_version':1,'engine_contract':1,'content_version':version,'input_fingerprint':fingerprint,'catalog_version':source_manifest['content_version'],'crafting_version':pack['content_version'],'inputs':inputs,'ownership':'read-only-content; user state excluded'}
   db.executemany('INSERT INTO content_metadata VALUES (?,?)',[(k,encoded(v))for k,v in sorted(metadata.items())])
   insert_normalized(db,pack,records,json.loads(docs['sources.json']),json.loads(docs['entities.json']),json.loads(merchant_bytes),prices,variants)
   db.commit();db.execute('VACUUM')
  counts=validate_database(base);payload=base.read_bytes()
  manifest={'schema_version':1,'engine_contract':1,'content_version':version,'database':'kahns-content.db','database_sha256':sha(payload),'bytes':len(payload),'datasets':{'catalog_version':source_manifest['content_version'],'crafting_version':pack['content_version'],'merchant_schema_version':json.loads(merchant_bytes)['schema_version'],'clarification_schema_version':json.loads(clarification_bytes)['schema_version']},'counts':counts,'inputs':inputs,'documents':{path:sha(value.encode())for path,value in sorted(docs.items())},'user_state_included':False,'derived_index_overrides':{'unpriced_family_ids':sorted({r['parent_item_id']for r in variants}),'classification_view':'effective_tags','taxonomy_resolutions':resolved},'unresolved_entity_refs':sorted({parent for row in json.loads(docs['entities.json'])['entities']for parent in row.get('parent_ids',[])if parent not in {e['id']for e in json.loads(docs['entities.json'])['entities']}})}
  manifest_bytes=(json.dumps(manifest,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
  # Publish only fully validated outputs; no active device or user save is touched.
  for filename,value in [('kahns-content.db',payload),('content-manifest.json',manifest_bytes)]:
   staged=output/(filename+'.tmp');staged.write_bytes(value);os.replace(staged,output/filename)
  zip_path=output/'kahns-content.zip.tmp'
  with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as package:
   for filename,value in [('content-manifest.json',manifest_bytes),('kahns-content.db',payload)]:
    info=zipfile.ZipInfo(filename,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;package.writestr(info,value,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
  os.replace(zip_path,output/'kahns-content.zip')
 return manifest

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--archive',type=Path,default=ROOT/'builds/shared-item-catalog-latest.zip');parser.add_argument('--output',type=Path,default=ROOT/'outputs/shared-content');parser.add_argument('--validate',type=Path);parser.add_argument('--if-current',action='store_true',help='Reuse only if all source hashes, DB integrity and ZIP bytes match');args=parser.parse_args()
 try:
  result=validate_database(args.validate)if args.validate else build(args.archive,args.output,if_current=args.if_current)
  print(json.dumps(result,indent=2))
 except(ValueError,sqlite3.Error,KeyError)as error:parser.exit(1,str(error)+'\n')
