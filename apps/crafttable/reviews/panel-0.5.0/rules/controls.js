const fs=require('node:fs'),assert=require('node:assert/strict');
const p=JSON.parse(fs.readFileSync(process.argv[3])),e=require(process.argv[2]).create(p),allRequirements=[...new Set(p.recipes.flatMap(r=>r.requirements))],produced=new Set(p.recipes.flatMap(r=>r.outputs.map(o=>o.item_id)));
let completed=0,rejected=0;
for(const r of p.recipes){
 const s=e.fresh();s.requirements=allRequirements.slice();for(const i of p.items)if(!produced.has(i.id))s.inventory[i.id]=5000;
 const before=JSON.stringify(s),plan=e.plan(r.id,s,1,{physical_materials:true});assert.equal(plan.ready,true,r.id);
 let n=e.craft(s,r.id,1,{physical_materials:true});assert.equal(JSON.stringify(s),before);
 if(plan.hours){assert.equal(n.inventory[r.outputs[0].item_id]||0,0);n=e.work(n,n.projects[0].id,plan.hours);}
 assert.equal(n.inventory[r.outputs[0].item_id],r.outputs[0].quantity);e.validate(JSON.parse(JSON.stringify(n)));completed++;
 const empty=e.fresh(),prior=JSON.stringify(empty);assert.throws(()=>e.craft(empty,r.id));assert.equal(JSON.stringify(empty),prior);rejected++;
}
const newIDs=['eyepatch','samurai-armor','katana','boomerang','grappling-hook','rope','crossbow-grappling-launcher'];let direct=0,batch=0,toolNegatives=0,materialNegatives=0;
for(const slug of newIDs){
 const r=e.recipes.get('recipe:make-'+slug),s=e.fresh();s.requirements=allRequirements.slice();r.inputs.forEach(i=>s.inventory[i.item_id]=i.quantity*2);let plan=e.plan(r.id,s,2,{physical_materials:true});assert.equal(plan.ready,true,slug);let n=e.craft(s,r.id,2,{physical_materials:true});n=e.work(n,n.projects[0].id,plan.hours);assert.equal(n.inventory[r.outputs[0].item_id],2);assert.throws(()=>e.work(n,n.projects[0].id,1));batch++;
 const missingTool=JSON.parse(JSON.stringify(s));missingTool.requirements=[];assert.equal(e.plan(r.id,missingTool,1,{physical_materials:true}).ready,false);toolNegatives++;
 if(r.physical_materials_required){assert.equal(e.plan(r.id,s).ready,false);materialNegatives++;}
 const one=e.fresh();one.requirements=r.requirements.slice();r.inputs.forEach(i=>one.inventory[i.item_id]=i.quantity);plan=e.plan(r.id,one,1,{physical_materials:true});assert.equal(plan.ready,true);assert.equal(plan.hours,e.processes.get(r.process_id).duration_hours);direct++;
}
let s=e.fresh();s.requirements=allRequirements.slice();s.inventory={'srd:light-crossbow':1,'srd:grappling-hook':1,'srd:rope':1,'supplies:tinker':10};s.protected_items=['srd:light-crossbow'];assert.equal(e.plan('recipe:make-crossbow-grappling-launcher',s,1,{physical_materials:true}).ready,false);
let localRejections=0;for(const i of p.items.filter(i=>i.offline_card)) {s=e.fresh();s.inventory[i.id]=1;let before=JSON.stringify(s);assert.throws(()=>e.prepareTransfer(s,i.id,1,'armory'));assert.equal(JSON.stringify(s),before);localRejections++;}
s=e.fresh();s.requirements=['Smith’s Tools'];s.inventory={'bg3:rogues':30,'bg3:bullywug':30};assert.equal(e.plan('recipe:make-katana',s).ready,false);s.inventory={'supplies:smith':25};assert.equal(e.plan('recipe:brew-healing',s).ready,false);
const shop=e.stock('shop:wayfarers-workshop','2026-11-19');for(const i of p.items.filter(i=>i.offline_card)){assert(shop.some(row=>row.item_id===i.id));assert.equal(e.price(i.id,30,'shop:wayfarers-workshop'),i.price_cp);}
console.log(JSON.stringify({completed,rejected,direct,batch,toolNegatives,materialNegatives,localTransferRejectedUnchanged:localRejections,crossRulesetNegatives:2,protectedChassis:true,newShopLocalDesigns:5}));
