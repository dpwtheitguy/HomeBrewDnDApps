const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../../..'),pack=JSON.parse(fs.readFileSync(path.join(root,'catalog/crafting/crafting.json'))),e=require(path.join(root,'shared/crafting/engine.js')).create(pack);
for(const r of pack.recipes.filter(r=>r.id.startsWith('recipe:enchant-'))){
 let s=e.fresh();s.inventory=Object.fromEntries(r.inputs.map(i=>[i.item_id,i.quantity]));
 assert.equal(e.plan(r.id,s).ready,false,'missing proficiency must block '+r.id);
 s.requirements=r.requirements.slice();let p=e.plan(r.id,s);assert.equal(p.ready,true);
 let n=e.craft(s,r.id),id=n.projects[0].id,out=r.outputs[0].item_id;
 assert.equal(n.inventory[out]||0,0);n=e.work(n,id,p.hours-1);assert.equal(n.inventory[out]||0,0);
 n=e.work(n,id,1);assert.equal(n.inventory[out],1);assert.throws(()=>e.work(n,id,1));assert.equal(n.inventory[r.inputs[0].item_id]||0,0);
}
let s=e.fresh();s.requirements=['Arcana','Smith’s Tools'];s.inventory={'supplies:smith':7,'supplies:magic':200};let p=e.plan('recipe:enchant-longsword',s);assert.equal(p.ready,true);assert.equal(p.hours,96);
s.inventory={'srd:longsword-plus-1':1,'supplies:magic':200};assert.equal(e.plan('recipe:enchant-longsword',s).ready,false);
console.log('PASS all 51 enhancement routes: prerequisites, consumption, timed award, duplicate guard; raw longsword chain and no magical chassis substitution');
// A nonempty recipe can require a separate DM-approved material confirmation.
// Do not let an alternative/old field spelling silently bypass that contract.
const flagged=JSON.parse(JSON.stringify(pack));flagged.recipes.find(r=>r.id==='recipe:enchant-longsword').physical_materials_required=true;
const gated=require(path.join(root,'shared/crafting/engine.js')).create(flagged);s=gated.fresh();s.requirements=['Arcana','Smith’s Tools'];s.inventory={'srd:longsword':1,'supplies:magic':200};
const before=JSON.stringify(s);assert.equal(gated.plan('recipe:enchant-longsword',s).physical_materials_required,true);assert.equal(gated.plan('recipe:enchant-longsword',s).ready,false);assert.throws(()=>gated.craft(s,'recipe:enchant-longsword'));assert.equal(JSON.stringify(s),before);
assert.equal(gated.plan('recipe:enchant-longsword',s,1,{physical_materials:true}).ready,true);
flagged.recipes.find(r=>r.id==='recipe:enchant-longsword').physical_materials_required=false;flagged.recipes.find(r=>r.id==='recipe:make-longsword').physical_materials_required=true;
const recursive=require(path.join(root,'shared/crafting/engine.js')).create(flagged);s.inventory={'supplies:smith':7,'supplies:magic':200};assert.equal(recursive.plan('recipe:enchant-longsword',s).ready,false);assert.equal(recursive.plan('recipe:enchant-longsword',s,1,{physical_materials:true}).ready,true);
console.log('PASS explicit material confirmation on nonempty recipes and recursive prerequisites; rejected actions preserve state');

// Approved tool-route identities must survive removal of a recipe from a pack.
for(const slug of ['shield','pistol','musket']) {
 const recipeId='recipe:enchant-'+slug,recipe=pack.recipes.find(r=>r.id===recipeId);let old=e.fresh();old.requirements=recipe.requirements.slice();old.inventory=Object.fromEntries(recipe.inputs.map(i=>[i.item_id,i.quantity]));old=e.craft(old,recipeId);
 const changed=JSON.parse(JSON.stringify(pack));changed.recipes=changed.recipes.filter(r=>r.id!==recipeId);
 const upgraded=require(path.join(root,'shared/crafting/engine.js')).create(changed);let restored=upgraded.migrate(JSON.parse(JSON.stringify(old)));restored=upgraded.work(restored,restored.projects[0].id,restored.projects[0].total_hours);assert.equal(restored.inventory[recipe.outputs[0].item_id],1);
 const invalid=JSON.parse(JSON.stringify(old));invalid.requirements.push('Invented universal proficiency');assert.throws(()=>upgraded.migrate(invalid));
}
console.log('PASS removed shield/firearm recipe agreements complete; unknown proficiencies remain rejected');
