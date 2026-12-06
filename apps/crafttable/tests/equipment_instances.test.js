const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../../..'),pack=JSON.parse(fs.readFileSync(path.join(root,'catalog/crafting/crafting.json'))),create=require(path.join(root,'shared/crafting/engine.js')).create,e=create(pack),id='mod:armor-spikes';
let checks=0;function test(name,run){run();checks++;console.log('PASS '+name)}
function seed(){let s=e.fresh();s.inventory={'srd:plate-armor-plus-1':2,'supplies:smith':100};s.requirements=['Smith’s Tools'];return s}
function owned(){return e.individualizeEquipment(seed(),'srd:plate-armor-plus-1','Grandfather’s plate','Engraved inside the collar.')}
function rejected(s,fn,match){const before=JSON.stringify(s);assert.throws(fn,match);assert.equal(JSON.stringify(s),before)}
test('one identified suit leaves the stack and retains distinct notes and +1 base identity',()=>{
 let s=owned();assert.equal(s.schema_version,3);assert.equal(s.inventory['srd:plate-armor-plus-1'],1);assert.equal(s.equipment_instances.length,1);let a=s.equipment_instances[0];assert.equal(a.item_id,'srd:plate-armor-plus-1');assert.equal(a.notes,'Engraved inside the collar.');
 s=e.individualizeEquipment(s,'srd:plate-armor-plus-1','Travel plate','Another suit');assert.equal(s.inventory['srd:plate-armor-plus-1'],0);assert.notEqual(s.equipment_instances[0].id,s.equipment_instances[1].id);
});
test('nonowned, nonarmor and protected or reserved bases reject without mutation',()=>{
 let s=e.fresh();rejected(s,()=>e.individualizeEquipment(s,'srd:plate-armor','Missing',''));
 s=seed();rejected(s,()=>e.individualizeEquipment(s,'srd:battleaxe','Not armor',''));
 s=e.setProtected(s,'srd:plate-armor-plus-1',true);rejected(s,()=>e.individualizeEquipment(s,'srd:plate-armor-plus-1','Protected',''));
 s=e.fresh();s.inventory={'srd:plate-armor':1};s=e.savePlan(s,'recipe:enchant-plate-armor');rejected(s,()=>e.individualizeEquipment(s,'srd:plate-armor','Reserved',''));
});
test('installation requires DM approval, real unreserved materials and proficiency',()=>{
 let s=owned(),iid=s.equipment_instances[0].id;rejected(s,()=>e.startModification(s,iid,id,{dm_approved:false}));s.requirements=[];rejected(s,()=>e.startModification(s,iid,id,{dm_approved:true}));s.requirements=['Smith’s Tools'];s.inventory['supplies:smith']=24;rejected(s,()=>e.startModification(s,iid,id,{dm_approved:true}));
 s.inventory['supplies:smith']=25;s=e.setProtected(s,'supplies:smith',true);rejected(s,()=>e.startModification(s,iid,id,{dm_approved:true}));s=e.setProtected(s,'supplies:smith',false);s=e.savePlan(s,'recipe:make-plate-armor');rejected(s,()=>e.startModification(s,iid,id,{dm_approved:true}));
});
test('installation consumes materials once, locks same suit and awards one snapshotted modification',()=>{
 let s=owned(),iid=s.equipment_instances[0].id;s=e.startModification(s,iid,id,{dm_approved:true});assert.equal(s.inventory['supplies:smith'],75);assert.equal(s.inventory['srd:plate-armor-plus-1'],1);assert.equal(s.equipment_instances[0].modifications.length,0);rejected(s,()=>e.startModification(s,iid,id,{dm_approved:true}));
 const pid=s.equipment_projects[0].id;s=e.workModification(s,pid,15);assert.equal(s.equipment_instances[0].modifications.length,0);s=e.workModification(s,pid,1);assert.equal(s.equipment_instances[0].modifications.length,1);assert.equal(s.equipment_instances[0].item_id,'srd:plate-armor-plus-1');assert.equal(s.equipment_instances[0].label,'Grandfather’s plate');assert.equal(s.equipment_instances[0].notes,'Engraved inside the collar.');rejected(s,()=>e.workModification(s,pid,1));rejected(s,()=>e.startModification(s,iid,id,{dm_approved:true}));
});
test('latest correction safely restores base ownership, install materials and completion progress',()=>{
 let s=owned();s=e.undo(s,s.history.at(-1).id);assert.equal(s.inventory['srd:plate-armor-plus-1'],2);assert.equal(s.equipment_instances.length,0);
 s=owned();const iid=s.equipment_instances[0].id;s=e.startModification(s,iid,id,{dm_approved:true});s=e.undo(s,s.history.at(-1).id);assert.equal(s.inventory['supplies:smith'],100);assert.equal(s.equipment_projects.length,0);
 s=e.startModification(s,iid,id,{dm_approved:true});const pid=s.equipment_projects[0].id;s=e.workModification(s,pid,16);s=e.undo(s,s.history.at(-1).id);assert.equal(s.equipment_instances[0].modifications.length,0);assert.equal(s.equipment_projects[0].status,'active');s=e.workModification(s,pid,16);assert.equal(s.equipment_instances[0].modifications.length,1);
});
test('instance details survive active work and last edit can be corrected',()=>{
 let s=owned(),iid=s.equipment_instances[0].id;s=e.startModification(s,iid,id,{dm_approved:true});s=e.setEquipmentDetails(s,iid,'Named anew','Do not polish engraving.');assert.equal(s.equipment_instances[0].label,'Named anew');s=e.undo(s,s.history.at(-1).id);assert.equal(s.equipment_instances[0].label,'Grandfather’s plate');
 rejected(s,()=>e.setEquipmentDetails(s,iid,'x'.repeat(121),''));rejected(s,()=>e.setEquipmentDetails(s,iid,'Valid','x'.repeat(2001)));
});
test('invisible-only armor names reject atomically while meaningful international names preserve joiners',()=>{
 const invisible=['\u200b','\u200c\u200d','\u2060\ufeff','\u202a\u202c','\ufe0f','\udb40\udd00','\u0000','\u2800','\u3164'];
 for (const label of invisible) {
  let s=seed();rejected(s,()=>e.individualizeEquipment(s,'srd:plate-armor-plus-1',label,''),/visible name/);
  s=owned();rejected(s,()=>e.setEquipmentDetails(s,s.equipment_instances[0].id,label,''),/visible name/);
 }
 for (const label of ['می\u200cخواهم','क्\u200dष','👨\u200d👩\u200d👧','e\u0301maille']) {
  let s=e.individualizeEquipment(seed(),'srd:plate-armor-plus-1',label,'');assert.equal(s.equipment_instances[0].label,label);
  s=e.setEquipmentDetails(s,s.equipment_instances[0].id,label,'');assert.equal(s.equipment_instances[0].label,label);
 }
});
test('instance armor cannot be flattened or sent from aggregate quantity after conversion',()=>{
 let s=owned();s=e.individualizeEquipment(s,'srd:plate-armor-plus-1','Second suit','');rejected(s,()=>e.prepareTransfer(s,'srd:plate-armor-plus-1',1,'armory'));
});
test('removed or changed definitions cannot rewrite promised effects or install duration',()=>{
 let s=owned(),iid=s.equipment_instances[0].id;s=e.startModification(s,iid,id,{dm_approved:true});const original=JSON.stringify(s.equipment_projects[0].terms),changed=JSON.parse(JSON.stringify(pack));changed.modifications=[];const next=create(changed);s=next.migrate(JSON.parse(JSON.stringify(s)));s=next.workModification(s,s.equipment_projects[0].id,16);const mod=s.equipment_instances[0].modifications[0];assert.equal(mod.definition_id,id);assert.deepEqual(mod.source_urls,pack.modifications[0].source_urls || [pack.modifications[0].source_url]);const terms=Object.assign({},mod);delete terms.project_id;delete terms.installed_at;assert.equal(JSON.stringify(terms),original);
});
test('malformed duplicate identities, incompatible modifications and inconsistent project status reject',()=>{
 let s=owned();s.equipment_instances.push(JSON.parse(JSON.stringify(s.equipment_instances[0])));assert.throws(()=>e.validate(s));s=owned();s.equipment_instances[0].item_id='srd:battleaxe';assert.throws(()=>e.validate(s));s=owned();s=e.startModification(s,s.equipment_instances[0].id,id,{dm_approved:true});s.equipment_projects[0].status='complete';assert.throws(()=>e.validate(s));s=owned();delete s.equipment_instances;assert.throws(()=>e.migrate(s));
});
test('v2 saves and historical snapshots migrate once with original ownership and backup round trips preserved',()=>{
 let s=e.setQuantity(e.fresh(),'srd:plate-armor',2);s=e.setSettings(s,{gold_cp:50100});const old=JSON.parse(JSON.stringify(s));old.schema_version=2;delete old.equipment_instances;delete old.equipment_projects;for(const event of old.history)for(const key of ['before','after']){delete event[key].equipment_instances;delete event[key].equipment_projects}
 const before=JSON.stringify(old);let next=e.migrate(old);assert.equal(JSON.stringify(old),before);assert.equal(next.inventory['srd:plate-armor'],2);assert.equal(next.gold_cp,50100);assert.deepEqual(next.equipment_instances,[]);assert.equal(next.revision,old.revision);assert.equal(JSON.stringify(e.migrate(next)),JSON.stringify(next));assert.equal(JSON.stringify(e.migrate(JSON.parse(JSON.stringify(next)))),JSON.stringify(next));
 const smuggle=JSON.parse(JSON.stringify(old));smuggle.equipment_instances=[];assert.throws(()=>e.migrate(smuggle));
});
test('archived equipment history compacts per-ID while current effects and last undo stay complete',()=>{
 let s=e.fresh();s.inventory={'srd:plate-armor':50,'supplies:smith':1250};s.requirements=['Smith’s Tools'];
 for(let n=0;n<50;n++){s=e.individualizeEquipment(s,'srd:plate-armor','Owned plate '+n,'Unique engraving '+n);const iid=s.equipment_instances.at(-1).id;s=e.startModification(s,iid,id,{dm_approved:true});s=e.workModification(s,s.equipment_projects.at(-1).id,8);s=e.workModification(s,s.equipment_projects.at(-1).id,8);}
 const bytes=JSON.stringify(s).length;console.log('Equipment long-session size: '+bytes+' characters.');assert.ok(bytes<2000000);assert.equal(s.equipment_instances.length,50);assert.ok(s.equipment_instances.every(i=>i.modifications[0].rules.length));assert.equal(s.history[0].after.equipment_instances.length,1);assert.equal(s.history[0].archived,true);assert.equal(e.canUndo(s,s.history.at(-1).id),true);assert.equal(JSON.stringify(e.migrate(s)),JSON.stringify(s));
});
console.log('Completed '+checks+' equipment instance regression tests.');
