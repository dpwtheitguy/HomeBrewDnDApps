#!/usr/bin/env python3
"""Validate shared merchant locations and both standalone application mappings."""
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]

def check(condition,message):
    if not condition:raise ValueError(message)

def armory_shop_keys():
    source=(ROOT/'apps/arms-and-equipment/web/merchants.js').read_text()
    body=source.split('const merchantShops =',1)[1].split('const merchantCategories',1)[0]
    keys=set(re.findall(r'^    ([a-zA-Z][a-zA-Z0-9_-]*):\s*\{',body,re.M))
    check(bool(keys),'No Armory merchant keys discovered')
    return keys

def validate_data(directory,crafttable_shops,armory_keys):
    check(isinstance(directory,dict)and type(directory.get('schema_version'))is int and directory['schema_version']==1,'Unsupported merchant directory format')
    for key in ('content_version','authority'):check(isinstance(directory.get(key),str)and directory[key].strip(),'Missing '+key)
    collections={}
    for name,prefix in [('settings','setting:'),('regions','region:'),('settlements','settlement:'),('merchants','merchant:')]:
        rows=directory.get(name);check(isinstance(rows,list)and bool(rows),'Missing '+name)
        mapped={}
        for row in rows:
            check(isinstance(row,dict),'Invalid '+name+' record')
            sid=row.get('id');check(isinstance(sid,str)and re.fullmatch(re.escape(prefix)+r'[a-z0-9-]+',sid),'Invalid '+name+' identity')
            check(sid not in mapped,'Duplicate identity '+sid);mapped[sid]=row
            check(isinstance(row.get('name'),str)and row['name'].strip(),'Missing name '+sid)
        collections[name]=mapped
    settings,regions,towns,merchants=(collections[k]for k in ['settings','regions','settlements','merchants'])
    for region in regions.values():check(region.get('setting_id')in settings,'Unknown setting for '+region['id'])
    for town in towns.values():check(town.get('region_id')in regions,'Unknown region for '+town['id'])
    cf_ids={shop['id']for shop in crafttable_shops};cf_seen=set();arm_seen=set()
    for merchant in merchants.values():
        mid=merchant['id'];setting=merchant.get('setting_id');region=merchant.get('region_id');town=merchant.get('settlement_id')
        check(setting in settings and region in regions,'Unknown setting/region for '+mid)
        check(regions[region]['setting_id']==setting,'Setting/region mismatch for '+mid)
        check('settlement_id'in merchant and(town is None or town in towns),'Unknown settlement for '+mid)
        if town is not None:check(towns[town]['region_id']==region,'Settlement/region mismatch for '+mid)
        check(merchant.get('provenance_kind')in('original-campaign-shop','published-setting-merchant'),'Invalid provenance '+mid)
        check(isinstance(merchant.get('description'),str)and merchant['description'].strip(),'Missing description '+mid)
        if merchant['provenance_kind']=='published-setting-merchant':check(isinstance(merchant.get('source_url'),str)and merchant['source_url'].startswith('https://'),'Published merchant needs a source '+mid)
        cf=merchant.get('crafttable_shop_id');arm=merchant.get('armory_shop_key');check(cf is not None or arm is not None,'Merchant has no app mapping '+mid)
        if cf is not None:
            check(cf in cf_ids and cf not in cf_seen,'Unknown or multiply mapped Crafttable shop '+str(cf));cf_seen.add(cf)
            shop=next(shop for shop in crafttable_shops if shop['id']==cf);check(shop['name']==merchant['name'],'Crafttable name mismatch '+mid)
        if arm is not None:
            check(arm in armory_keys and arm not in arm_seen,'Unknown or multiply mapped Armory shop '+str(arm));arm_seen.add(arm)
    check(cf_seen==cf_ids,'Some Crafttable shops have no shared merchant identity: '+str(sorted(cf_ids-cf_seen)))
    check(arm_seen==set(armory_keys),'Some Armory shops have no shared merchant identity: '+str(sorted(set(armory_keys)-arm_seen)))
    return directory

def validate():
    directory=json.loads((ROOT/'catalog/merchants/directory.json').read_text());pack=json.loads((ROOT/'catalog/crafting/crafting.json').read_text())
    validate_data(directory,pack['shops'],armory_shop_keys())
    try:from jsonschema import Draft202012Validator
    except ImportError:extra=''
    else:
        Draft202012Validator(json.loads((ROOT/'catalog/merchants/schema.json').read_text())).validate(directory);extra=' and JSON Schema'
    print(f"Validated {len(directory['merchants'])} merchant identities, {len(pack['shops'])} Crafttable shops and {len(armory_shop_keys())} Armory mappings with location references{extra}.")
    return directory

if __name__=='__main__':validate()
