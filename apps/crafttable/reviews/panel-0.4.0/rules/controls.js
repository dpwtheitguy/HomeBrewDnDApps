const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../../../../..');
const p=JSON.parse(fs.readFileSync(path.join(root,'catalog/crafting/crafting.json'))),engine=require(path.join(root,'shared/crafting/engine.js')).create(p),allRequirements=[...new Set(p.recipes.flatMap(r=>r.requirements))];
const produced=new Set(p.recipes.flatMap(r=>r.outputs.map(o=>o.item_id)));
let completed=0,rejected=0;
for(const r of p.recipes){
 const s=engine.fresh();s.requirements=allRequirements.slice();
 for(const i of p.items)if(!produced.has(i.id))s.inventory[i.id]=5000;
 const before=JSON.stringify(s),plan=engine.plan(r.id,s,1,{physical_materials:true});
 assert.equal(plan.ready,true,r.id+' complete installed dependency closure');
 let n=engine.craft(s,r.id,1,{physical_materials:true});assert.equal(JSON.stringify(s),before,r.id+' immutable source');
 if(plan.hours)n=engine.work(n,n.projects[0].id,plan.hours);
 assert.equal(n.inventory[r.outputs[0].item_id],1,r.id+' one output');engine.validate(JSON.parse(JSON.stringify(n)));completed++;
 const empty=engine.fresh(),prior=JSON.stringify(empty);assert.throws(()=>engine.craft(empty,r.id),r.id+' empty case');assert.equal(JSON.stringify(empty),prior);rejected++;
}
const s=engine.fresh();s.requirements=['Herbalism Kit'];s.inventory={'bg3:healing':4,'bg3:rogues':30,'bg3:bullywug':30};assert.equal(engine.plan('recipe:brew-srd-healing',s).ready,false);
s.inventory={'supplies:herbal':100};assert.equal(engine.plan('recipe:brew-healing',s).ready,false);
s.inventory={'srd:longsword':1,'supplies:magic':200};s.requirements=['Arcana','Smith’s Tools'];s.protected_items=['srd:longsword'];assert.equal(engine.plan('recipe:enchant-longsword',s).ready,false);
console.log(JSON.stringify({completed,rejected,source_immutability:true,cross_ruleset_rejections:2,protected_chassis_rejected:true}));
