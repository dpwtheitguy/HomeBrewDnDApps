#!/usr/bin/env python3
"""Add a versioned homebrew modification; do not mint spiked base-item rows."""
import hashlib,json,sqlite3,tempfile
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
def apply():
 pth=ROOT/'catalog/crafting/crafting.json';p=json.loads(pth.read_text())
 with ZipFile(ROOT/'builds/shared-item-catalog-latest.zip') as z,tempfile.TemporaryDirectory() as td:
  m=json.loads(z.read('manifest.json'))
  with sqlite3.connect(z.extract(m['database'],td)) as db:
   records={x['id']:x for raw, in db.execute('select data_json from items') for x in [json.loads(raw)]}
 compatible=[]
 for i in p['items']:
  a=records.get(i['catalog_item_id'],{}).get('mechanics',{}).get('armor')
  if i['ruleset']=='dnd-2024' and ((a and a.get('name')!='Shield') or i.get('equipment_profile',{}).get('kind')=='armor'):compatible.append(i['id'])
 rules=[
 {'title':'Homebrew modification','text':'Functional armor spikes are a DM-approved campaign modification. They add 3 lb and an estimated 50 gp to the ordinary guide appraisal, but do not increase Armor Class or change the armor’s training, Strength, Stealth, Dexterity cap, don/doff or magic properties.'},
 {'title':'Training and Spike Attack','text':'To use these benefits, you must wear the modified suit and have training with that armor. Its spikes count as a Simple Melee weapon, reach 5 ft. As part of your Attack action, you can use one of your attacks to make a spike attack. Use Strength for its attack and damage rolls; add Proficiency Bonus to its attack roll only if proficient with Simple weapons. On a hit: 1d4 Piercing damage + your Strength modifier. Normal critical-hit rules apply to this weapon attack. The modification grants no extra attack or Bonus Action.'},
 {'title':'Grappling Spikes','text':'Once on each of your turns, while wearing this armor and possessing training with it, when an Unarmed Strike made as part of your Attack action successfully causes a creature not already Grappled by you to become Grappled by you, you may deal 1d4 Piercing damage to it. This rider deals 1d4 only: do not add ability modifiers, magical armor bonuses, or weapon or Unarmed Strike damage bonuses. This is not a weapon hit, involves no attack roll and cannot critically hit. Resistance, immunity and vulnerability apply normally. There is no damage for a failed grapple, continuing to hold someone, being grappled, a Bonus Action or Reaction grapple, or ordinary contact.'},
 {'title':'Normal 2024 grapple requirements','text':'For an ordinary Unarmed Strike grapple, the target chooses a Strength or Dexterity saving throw against DC 8 + your Strength modifier + your Proficiency Bonus. You need a free hand and a target within 5 ft that is no more than one size larger than you, unless another feature explicitly changes these requirements. Spikes do not automatically grapple a target or remove these restrictions.'},
 {'title':'Stacking and weapon limits','text':'There is no Light or Finesse property or weapon mastery. Worn armor spikes do not count as a weapon held in a hand. Armor and shield spike modifications share one once-per-own-turn grapple-damage limit; multiple installations cannot add extra dice. An armor’s magical AC bonus does not improve spike attack or damage rolls. Installation grants no automatic retaliation or per-round squeeze damage.'},
 {'title':'Installation, ownership and transfer','text':'One installation affects one named owned suit. The suit remains your property but is unavailable for other use during its 16-hour installation project. Its base item identity, enchantments, label and notes stay intact. Named/customized equipment is kept separately from stack quantities and cannot be flattened into an ordinary Armory transfer. Removal and salvage are not defined in this version.'}]
 mod={'id':'mod:armor-spikes','version':1,'name':'Armor Spikes','compatible_item_ids':sorted(compatible),'inputs':[{'item_id':'supplies:smith','quantity':25}],'requirements':['Smith’s Tools'],'duration_hours':16,'weight_delta_lb':3,'price_delta_cp':5000,'source_url':'https://www.dndbeyond.com/posts/860-barbarian-101-path-of-the-battlerager','source_urls':['https://www.dndbeyond.com/posts/860-barbarian-101-path-of-the-battlerager','https://www.dndbeyond.com/sources/dnd/br-2024/rules-glossary#UnarmedStrike'],'changes':'Homebrew equipment adaptation inspired by the legacy Battlerager. Normal Attack-action weapon attack replaces its subclass Bonus Action feature. Successful-new-grapple damage is flat 1d4, optional, once on the wearer’s turn via Attack action only. Installation cost, work time, compatibility and added weight are campaign estimates, not published 2024 crafting prices. No class features or magical armor attack bonuses are granted.','steps':[{'order':1,'text':'Set aside one owned compatible armor instance. Confirm Smith’s Tools proficiency and access, DM approval and 25 gp of suitable smithing materials.'},{'order':2,'text':'Consume the fitting materials and reserve this exact suit. Work 16 hours (two eight-hour workdays) fitting reinforced mountings and 3 lb of functional spikes.'},{'order':3,'text':'Install one Armor Spikes modification on that same suit. Preserve its base armor, existing enchantments, personal name and notes. Read both attack modes and limits before play.'}],'rules':rules}
 existing=p.get('modifications',[])
 if any(x['id']==mod['id'] for x in existing):
  print('Armor Spikes already onboarded; no changes.');return
 p.setdefault('modifications',[]).append(mod);p['content_version']='2026-11-19.4';pth.write_text(json.dumps(p,indent=2,ensure_ascii=False)+'\n')
 ledger={'schema_version':1,'batch':'armor-spikes-2026-11-19','modification_ids':[mod['id']],'compatible_item_ids':mod['compatible_item_ids'],'source_urls':mod['source_urls'],'source_kind':'homebrew-adaptation','definition_sha256':hashlib.sha256(json.dumps(mod,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'preservation':'No catalog item or recipe added or overwritten. Installation targets an owned instance and preserves base identity.'}
 (ROOT/'catalog/crafting/batches/armor-spikes-2026-11-19.json').write_text(json.dumps(ledger,indent=2,ensure_ascii=False)+'\n')
 print('Added Armor Spikes for',len(compatible),'armor profiles')
if __name__=='__main__':apply()
