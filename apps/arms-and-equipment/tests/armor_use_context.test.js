'use strict';
// Exercise the actual renderer with real packaged source records and the shared
// offline cards. Assertions concern operative rules and exceptions, not wording.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),cp=require('child_process'),path=require('path');
const root=path.resolve(__dirname,'../../..');
const python=fs.existsSync(path.join(root,'.cache/crafttable-qa-venv/bin/python'))?path.join(root,'.cache/crafttable-qa-venv/bin/python'):'python3';
const input=JSON.parse(cp.execFileSync(python,['-c',`
import sys,json
sys.path.insert(0,'scripts')
from shared_content_tools import open_database,read_document
apk='builds/crafttable-companion-arms-and-equipment-debug.apk'
with open_database(apk)as(db,_): records={id:json.loads(text)for id,text in db.execute('SELECT id,data_json FROM items')}
print(json.dumps({'records':records,'cards':json.loads(read_document(apk,'web/item-details.json')),'published':json.loads(read_document(apk,'web/published-2024-armor-facts.json'))}))
`],{cwd:root,maxBuffer:30*1024*1024}).toString());
const code=fs.readFileSync(path.join(root,'apps/arms-and-equipment/web/item-details.js'),'utf8');
let rendered=[];const context={equipmentRulesUrl:'https://www.dndbeyond.com/sources/dnd/br-2024/equipment',Armory:{item:id=>JSON.stringify(input.records[id])},itemDetailsSection:(panel,title,fields,url)=>rendered.push({title,fields,url})};
vm.createContext(context);vm.runInContext(code.slice(code.indexOf('function addShared2024ArmorUse('),code.indexOf('function addRecordedEncounters(')),context);
const id=slug=>'open5e-srd-2024:srd-2024_'+slug;
const sharedBefore=JSON.stringify(input.cards);
function use(slug,rule,override){rendered=[];let item=JSON.parse(JSON.stringify(input.records[id(slug)]));assert(item,slug);if(override)Object.assign(item,override);context.addPublishedEquipment({},item,input.published,rule?{records:{},modern:{[item.id]:rule}}:null,input.cards);return rendered;}
function text(rows){return rows.flatMap(r=>r.fields.map(f=>f.join(': '))).join('\n');}
for(const [slug,threshold]of [['plate-armor',15],['chain-mail',13]]){
 const rows=use(slug),s=text(rows);assert(s.includes('Armor class: '+(slug==='plate-armor'?'18':'16')));assert(s.includes('below '+threshold));assert(s.includes('10 ft'));
 assert(s.includes('Disadvantage on D20 Tests involving Strength or Dexterity'));assert(s.includes('prevents spellcasting'));assert(s.includes('one suit'));
 assert(!s.includes('below '+(threshold+1)),'Meeting the requirement must avoid the penalty');assert(rows.some(r=>r.url.endsWith('#Armor')));
}
const leather=text(use('leather-armor'));assert(leather.includes('prevents spellcasting'));assert(!leather.includes('Strength penalty'));
for(const slug of ['shield','shield-plus-1']){
 const s=text(use(slug));assert(s.includes('only if you have shield training'));assert(s.includes('one shield'));assert(s.includes('Utilize action'));assert(s.includes(slug==='shield'?'+2':'+3'));
 assert(!s.includes('prevents spellcasting')&&!s.includes('D20 Tests')&&!s.includes('Strength penalty'),'Body armor penalties must not leak into shields');
}
const animated=text(use('animated-shield'));assert(animated.includes('hands-free'));assert(animated.includes('ordinary 2024 rules'));assert(animated.includes('special abilities can change'));
const mithral=text(use('plate-armor',{mithral:true,training:'Heavy armor',source:'source',effect:'Mithral armor'}));assert(mithral.includes('Strength requirement: None'));assert(!mithral.includes('Strength penalty'));assert(mithral.includes('prevents spellcasting'));
for(const ruleset of ['bg3','dnd-2014'])assert(!use('plate-armor',null,{ruleset}).some(r=>r.title==='Ordinary 2024 armor use'),'Raw older/source-game profiles retain their own rules');
assert.strictEqual(JSON.stringify(input.cards),sharedBefore,'Rendering must not rewrite shared reference cards');
console.log('PASS real Plate/Chain/Leather/shield/+1/Mithral armor-use consequences, thresholds, modern-only scope and immutable shared cards.');
