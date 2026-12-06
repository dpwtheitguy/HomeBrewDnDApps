'use strict';
// Exercise the real Armory clarification consumers without an Android save.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.resolve(__dirname,'../../..');
class Node {
 constructor(tag,text='',cls=''){this.tagName=tag.toUpperCase();this._text=text;this.children=[];this.dataset={};this.className=cls;this.parentElement=null;this.classList={contains:name=>this.className.split(' ').includes(name)};}
 get textContent(){return this._text+this.children.map(n=>n.textContent).join('');}
 set textContent(value){this._text=value;this.children=[];}
 appendChild(n){this.children.push(n);n.parentElement=this;return n;}
 querySelectorAll(selector){const key=selector==='[data-shared-clarification]'?'sharedClarification':selector==='[data-summary-clarification]'?'summaryClarification':null;return this.children.flatMap(n=>[...(key&&n.dataset[key]?[n]:[]),...n.querySelectorAll(selector)]);}
 querySelector(selector){return this.querySelectorAll(selector)[0]||null;}
 insertAdjacentElement(where,n){assert.equal(where,'afterend');const parent=this.parentElement;parent.children.splice(parent.children.indexOf(this)+1,0,n);n.parentElement=parent;}
 remove(){this.parentElement.children=this.parentElement.children.filter(n=>n!==this);}
}
const context={fetch:async()=>({ok:true,json:async()=>null}),element:(tag,text='',cls='')=>new Node(tag,text,cls),feetText:x=>x,sourceLink:(url,label)=>{const n=new Node('a',label);n.href=url;return n;},statList:(panel,rows)=>rows.forEach(([label,text])=>{panel.appendChild(new Node('dt',label));panel.appendChild(new Node('dd',text));})};
vm.createContext(context);vm.runInContext(fs.readFileSync(path.join(root,'apps/arms-and-equipment/web/item-details.js'),'utf8'),context);
const overlay=JSON.parse(fs.readFileSync(path.join(root,'shared/crafting/item-clarifications.json'),'utf8'));
let notes=0;
for(const [id,row]of Object.entries(overlay.records)){
 const item={id,ruleset:row.ruleset,description:'Original source description remains immutable.'};
 const panel=new Node('section');context.addSharedItemClarifications(panel,item,overlay);context.addSharedItemClarifications(panel,item,overlay);
 assert.equal(panel.children.length,row.notes.length,'no duplicate panels');
 for(const note of row.notes){const node=panel.children.find(n=>n.textContent.includes(note.text));assert(node,'full note renders');assert(node.children.some(n=>n.href===note.source_url),'source link renders');notes++;}
 if(row.description){
  const inspection=new Node('section'),original=new Node('p',item.description,'detail-description');inspection.appendChild(original);
  const effective=context.applySharedItemDescription(inspection,item,overlay,item.description);
  assert.equal(effective,row.description.text);assert.equal(original.textContent,effective);assert.equal(item.description,'Original source description remains immutable.');
  context.applySharedItemDescription(inspection,item,overlay,item.description);assert.equal(inspection.querySelectorAll('[data-summary-clarification]').length,1);
  const references=inspection.querySelector('[data-summary-clarification]');assert.equal(references.textContent,'Summary source 1 · Summary source 2','summary source links have readable labels and a visible separator');assert.deepEqual(references.children.filter(n=>n.href).map(n=>n.href),row.description.source_urls);
 }
 const wrongRules=new Node('section');context.addSharedItemClarifications(wrongRules,{id,ruleset:'dnd-2024'},overlay);assert.equal(wrongRules.children.length,0,'BG3 clarification cannot leak to tabletop');
}
assert.equal(notes,5);console.log('PASS real Armory consumers render all5 exact shared notes/source links once, correct Yellow Musk summary without mutating source, reject cross-ruleset leakage.');

// Run the exact shared-recipe consumer for every mapped recipe, using a section
// sink to inspect the generated fields rather than asserting source snippets.
const pack=JSON.parse(fs.readFileSync(path.join(root,'catalog/crafting/crafting.json'),'utf8'));
let sections=[];context.itemDetailsSection=(panel,label,fields)=>{const section={label,fields};sections.push(section);return section;};
let bg3=0,gated=0;
for(const recipe of pack.recipes){
 const mapped=pack.items.find(item=>recipe.outputs.some(output=>output.item_id===item.id)&&item.catalog_item_id);
 const linked=mapped||pack.items.find(item=>item.catalog_item_id&&recipe.inputs.some(input=>input.item_id===item.id));
 if(!linked)continue;
 sections=[];context.addSharedCraftingDetails({}, {id:linked.catalog_item_id},pack);
 const section=sections.find(row=>row.label.includes(recipe.name+' · '));assert(section,recipe.id);
 const fields=Object.fromEntries(section.fields);
 if(recipe.ruleset==='bg3'){assert(fields['Recipe scope'].includes('know the recipe'));assert(fields['Recipe scope'].includes('outside combat'));assert(fields['Recipe scope'].includes('DM’s approval'));bg3++;}
 else assert(!fields['Recipe scope'],'BG3 qualifiers cannot relabel tabletop rules');
 if(recipe.physical_materials_required||!recipe.inputs.length){assert(fields['Physical materials'].includes('every batch'));assert(fields['Physical materials'].includes('DM approval'));gated++;}
}
assert.equal(bg3,26);assert(gated>0);console.log('PASS all26 BG3 recipe panels keep known-recipe/out-of-combat/DM limits; '+gated+' linked physical-material recipes disclose confirmation, including nonempty-input recipes.');
