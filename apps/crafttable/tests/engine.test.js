const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const data = JSON.parse(fs.readFileSync(path.join(root, 'catalog/crafting/crafting.json')));
const engine = require(path.join(root, 'shared/crafting/engine.js')).create(data);
let checks = 0;
function test(name, run) { run(); checks++; console.log('PASS ' + name); }
test('raw herbs produce a potion in one exact transaction', () => {
    const state = engine.fresh(); state.inventory = {'bg3:rogues': 3, 'bg3:bullywug': 3};
    const before = JSON.stringify(state);
    const plan = engine.plan('recipe:brew-healing', state);
    assert.equal(plan.ready, true); assert.equal(plan.operations.length, 3);
    const next = engine.craft(state, 'recipe:brew-healing');
    assert.equal(next.inventory['bg3:healing'], 1);
    assert.equal(next.inventory['bg3:rogues'], 0); assert.equal(next.inventory['bg3:bullywug'], 0);
    assert.equal(JSON.stringify(state), before);
});
test('interchangeable extract chooses a variant available through raw herbs', () => {
    const state = engine.fresh(); state.inventory = {'bg3:balsam': 3, 'bg3:rogues': 3};
    assert.equal(engine.plan('recipe:brew-greater-healing', state).ready, true);
    const next = engine.craft(state, 'recipe:brew-greater-healing');
    assert.equal(next.inventory['bg3:greater-healing'], 1);
});
test('batch alchemy combines different craftable wildcard extracts without false shortages', () => {
    const state = engine.fresh();
    state.inventory = {'bg3:rogues': 6, 'bg3:bullywug': 3, 'bg3:mergrass': 3};
    const plan = engine.plan('recipe:brew-healing', state, 2);
    assert.equal(plan.ready, true);
    const next = engine.craft(state, 'recipe:brew-healing', 2);
    assert.equal(next.inventory['bg3:healing'], 2);
    assert.equal(next.inventory['bg3:bullywug'], 0);
    assert.equal(next.inventory['bg3:mergrass'], 0);
});
test('batch shortages do not mutate stock or spend the same extract twice', () => {
    const state = engine.fresh(); state.inventory = {'bg3:rogues-salts': 1, 'bg3:mergrass-suspension': 1};
    const plan = engine.plan('recipe:brew-healing', state, 2);
    assert.equal(plan.ready, false); assert.ok(Object.keys(plan.missing).length);
    assert.throws(() => engine.craft(state, 'recipe:brew-healing', 2));
    assert.equal(state.inventory['bg3:rogues-salts'], 1);
});
test('tabletop tool requirements gate a start and output is awarded once', () => {
    let state = engine.fresh(); state.inventory = {'supplies:herbal': 25};
    assert.equal(engine.plan('recipe:brew-srd-healing', state).ready, false);
    state.requirements = ['Herbalism Kit'];
    state = engine.craft(state, 'recipe:brew-srd-healing');
    assert.equal(state.inventory['supplies:herbal'], 0);
    assert.equal(state.inventory['srd:potion-of-healing'], 0);
    state = engine.work(state, state.projects[0].id, 8);
    assert.equal(state.inventory['srd:potion-of-healing'], 1);
    assert.throws(() => engine.work(state, state.projects[0].id, 1));
});
test('enchanting includes base weapon creation and all prerequisite work', () => {
    const state = engine.fresh(); state.inventory = {'supplies:smith': 5, 'supplies:magic': 200};
    state.requirements = ['Smith’s Tools', 'Arcana'];
    const plan = engine.plan('recipe:enchant-battleaxe', state);
    assert.equal(plan.ready, true); assert.equal(plan.hours, 88);
    const next = engine.craft(state, 'recipe:enchant-battleaxe');
    assert.equal(next.inventory['srd:battleaxe'], 0);
    assert.equal(next.inventory['srd:battleaxe-plus-1'], 0);
});
test('daily shop stock is stable and purchases survive save serialization', () => {
    const date = '2026-11-18'; const first = engine.stock('shop:field', date);
    assert.deepEqual(first, engine.stock('shop:field', date));
    assert.notDeepEqual(first, engine.stock('shop:field', '2026-11-19'));
    let state = engine.fresh(); state.gold_cp = 100000;
    state = engine.purchase(state, 'shop:field', 'bg3:rogues', 12, date);
    state = JSON.parse(JSON.stringify(state));
    assert.throws(() => engine.purchase(state, 'shop:field', 'bg3:rogues', 1, date));
    assert.equal(state.inventory['bg3:rogues'], 12);
});
test('invalid quantities and insufficient funds cannot alter the save', () => {
    const state = engine.fresh();
    assert.throws(() => engine.purchase(state, 'shop:field', 'bg3:rogues', 1, '2026-11-18'));
    assert.throws(() => engine.craft(state, 'recipe:brew-healing', -1));
    assert.throws(() => engine.craft(state, 'recipe:brew-healing', 1.5));
    assert.equal(state.gold_cp, 0);
    assert.deepEqual(state.inventory, {});
});
test('separate rulesets cannot substitute healing potions or ingredients', () => {
    const state = engine.fresh(); state.inventory = {'bg3:healing': 10}; state.requirements = ['Herbalism Kit'];
    assert.equal(engine.plan('recipe:brew-srd-healing', state).ready, false);
});
test('restore rejects arrays, nulls and omitted persistent maps', () => {
    for (const key of ['inventory', 'purchases']) {
        for (const malformed of [[], null, undefined]) {
            const state = engine.fresh(); state[key] = malformed;
            assert.throws(() => engine.validate(state));
        }
    }
});
test('legacy save migrates explicitly and preserves revision and resources', () => {
    const legacy = {schema_version:1,revision:17,inventory:{'bg3:rogues':3},gold_cp:1234,projects:[],purchases:{},requirements:[],persuasion:2,mode:'bg3'};
    const migrated = engine.migrate(legacy);
    assert.equal(migrated.schema_version,3); assert.equal(migrated.revision,17);
    assert.deepEqual(migrated.inventory,legacy.inventory); assert.equal(migrated.gold_cp,1234);
    assert.deepEqual(engine.validate(JSON.parse(JSON.stringify(migrated))),migrated);
    legacy.inventory=[]; assert.throws(()=>engine.migrate(legacy));
});
test('zero monetary cost does not remove physical material gate', () => {
    let state=engine.fresh(); state.mode='dnd-2024'; state.requirements=data.recipes.find(row=>row.id==='recipe:make-spear').requirements;
    assert.equal(engine.plan('recipe:make-spear',state).ready,false);
    assert.throws(()=>engine.craft(state,'recipe:make-spear',999));
    const next=engine.craft(state,'recipe:make-spear',2,{physical_materials:true});
    assert.equal(next.projects[0].outputs[0].quantity,2);
});
test('protected named and interchangeable ingredients are not consumed', () => {
    let state=engine.fresh(); state.inventory={'bg3:rogues-salts':1,'bg3:bullywug-suspension':1,'bg3:mergrass-suspension':1};
    state=engine.setProtected(state,'bg3:bullywug-suspension',true);
    const result=engine.craft(state,'recipe:brew-healing');
    assert.equal(result.inventory['bg3:bullywug-suspension'],1); assert.equal(result.inventory['bg3:mergrass-suspension'],0);
    state=engine.setProtected(state,'bg3:rogues-salts',true);
    assert.equal(engine.plan('recipe:brew-healing',state).ready,false);
});
test('explicit ingredient choice respects recipe category and ruleset', () => {
    const state=engine.fresh(); state.inventory={'bg3:rogues-salts':1,'bg3:bullywug-suspension':1,'bg3:mergrass-suspension':1};
    const next=engine.craft(state,'recipe:brew-healing',1,{choices:{suspension:'bg3:mergrass-suspension'}});
    assert.equal(next.inventory['bg3:bullywug-suspension'],1); assert.equal(next.inventory['bg3:mergrass-suspension'],0);
    assert.throws(()=>engine.plan('recipe:brew-healing',state,1,{choices:{suspension:'bg3:rogues-salts'}}));
});
test('ordered goals reserve owned supplies once without minting planned outputs', () => {
    let state=engine.fresh(); state.inventory={'bg3:rogues':3,'bg3:bullywug':3};
    state=engine.savePlan(state,'recipe:brew-healing',1,{});
    state=engine.savePlan(state,'recipe:brew-healing',1,{});
    const total=engine.planAll(state);
    assert.equal(total.rows[0].ready,true); assert.equal(total.rows[1].ready,false);
    assert.equal(total.reserved['bg3:rogues'],3); assert.equal(total.missing['bg3:rogues'],3);
    assert.equal(engine.plan('recipe:brew-healing',state).ready,false);
    assert.throws(()=>engine.craftSavedPlan(state,state.plans[1].id));
    state=engine.craftSavedPlan(state,state.plans[0].id);
    assert.equal(state.inventory['bg3:healing'],1); assert.equal(state.plans.length,1);
});
test('unready goals reserve available portions but never make phantom ingredients', () => {
    let state=engine.fresh(); state.inventory={'bg3:rogues':3};
    state=engine.savePlan(state,'recipe:brew-healing',1,{});
    state=engine.savePlan(state,'recipe:brew-healing',1,{});
    const result=engine.planAll(state);
    assert.equal(result.rows[0].ready,false); assert.equal(result.rows[1].ready,false);
    assert.equal(result.reserved['bg3:rogues'],3); assert.equal(result.missing['bg3:rogues'],3);
    assert.equal((result.missing['bg3:bullywug'] || 0)+(result.missing['bg3:mergrass'] || 0),6);
    const saved=JSON.parse(JSON.stringify(state)); assert.deepEqual(engine.planAll(saved),result);
});
test('basket groups duplicate lines and cannot partially checkout', () => {
    let state=engine.fresh(); state.gold_cp=100000;
    const lines=[{shop_id:'shop:field',item_id:'bg3:rogues',quantity:2},{shop_id:'shop:field',item_id:'bg3:rogues',quantity:3}];
    const quote=engine.quoteBasket(state,lines,'2026-11-18');
    assert.equal(quote.lines.length,1); assert.equal(quote.lines[0].quantity,5);
    const next=engine.checkout(state,lines,'2026-11-18');
    assert.equal(next.inventory['bg3:rogues'],5); assert.equal(next.gold_cp,state.gold_cp-quote.total_cp); assert.equal(next.history.length,1);
    const before=JSON.stringify(state);
    assert.throws(()=>engine.checkout(state,lines.concat({shop_id:'shop:field',item_id:'bg3:rogues',quantity:8}),'2026-11-18'));
    assert.equal(JSON.stringify(state),before);
    state.gold_cp=0; assert.throws(()=>engine.checkout(state,lines,'2026-11-18')); assert.equal(state.gold_cp,0);
});
test('merchant comparison quote uses the same pricing policy as checkout', () => {
    const altered=JSON.parse(JSON.stringify(data)); altered.shops.find(row=>row.id==='shop:field').price_multiplier=1.2;
    const local=require(path.join(root,'shared/crafting/engine.js')).create(altered),state=local.fresh(); state.gold_cp=100000;
    const quote=local.quoteBasket(state,[{shop_id:'shop:field',item_id:'bg3:rogues',quantity:1}],'2026-11-18');
    assert.equal(quote.total_cp,local.price('bg3:rogues',0,'shop:field'));
    assert.equal(local.checkout(state,quote.lines,'2026-11-18').gold_cp,state.gold_cp-quote.total_cp);
});
test('correction restores inventory, gold and stock together, once', () => {
    let state=engine.fresh(); state.gold_cp=100000;
    state=engine.purchase(state,'shop:field','bg3:rogues',12,'2026-11-18');
    const purchaseId=state.history[state.history.length-1].id;
    state=engine.undo(state,purchaseId);
    assert.equal(state.gold_cp,100000); assert.equal(state.inventory['bg3:rogues'] || 0,0);
    assert.throws(()=>engine.undo(state,purchaseId));
    state=engine.purchase(state,'shop:field','bg3:rogues',12,'2026-11-18'); assert.equal(state.inventory['bg3:rogues'],12);
});
test('dependent craft blocks reversal of the original purchase', () => {
    let state=engine.fresh(); state.gold_cp=100000;
    state=engine.purchase(state,'shop:field','bg3:rogues',3,'2026-11-18'); const id=state.history[state.history.length-1].id;
    state=engine.craft(state,'recipe:extract-rogues');
    assert.equal(engine.canUndo(state,id),false); assert.throws(()=>engine.undo(state,id));
});
test('project output promise survives changed recipe terms and process removal', () => {
    let state=engine.fresh(); state.inventory={'supplies:herbal':25}; state.requirements=['Herbalism Kit'];
    state=engine.craft(state,'recipe:brew-srd-healing');
    const changed=JSON.parse(JSON.stringify(data)); changed.recipes=changed.recipes.filter(row=>row.id!=='recipe:brew-srd-healing');
    const upgraded=require(path.join(root,'shared/crafting/engine.js')).create(changed);
    assert.deepEqual(upgraded.migrate(state).requirements,['Herbalism Kit']);
    const next=upgraded.work(state,state.projects[0].id,8);
    assert.equal(next.inventory['srd:potion-of-healing'],1); assert.equal(next.projects[0].recipe_version,1);
    const corrupt=JSON.parse(JSON.stringify(next)); corrupt.projects.push(corrupt.projects[0]); assert.throws(()=>upgraded.validate(corrupt));
});
test('project version update cannot alter promised quantities', () => {
    let state=engine.fresh(); state.inventory={'supplies:herbal':25}; state.requirements=['Herbalism Kit'];
    state=engine.craft(state,'recipe:brew-srd-healing');
    const changed=JSON.parse(JSON.stringify(data)); changed.recipes.find(row=>row.id==='recipe:brew-srd-healing').outputs[0].quantity=9;
    const upgraded=require(path.join(root,'shared/crafting/engine.js')).create(changed);
    assert.equal(upgraded.work(state,state.projects[0].id,8).inventory['srd:potion-of-healing'],1);
});
test('outgoing transfer conserves owned quantity, retains envelope and cannot undo', () => {
    let state=engine.fresh(); state.inventory={'bg3:healing':3};
    const transfer=engine.prepareTransfer(state,'bg3:healing',2,'armory','test-out-1');
    assert.equal(transfer.state.inventory['bg3:healing'],1); assert.equal(state.inventory['bg3:healing'],3);
    assert.deepEqual(transfer.state.transfers[0].envelope,transfer.envelope);
    assert.throws(()=>engine.prepareTransfer(transfer.state,'bg3:healing',1,'armory','test-out-1'));
    assert.throws(()=>engine.undo(transfer.state,transfer.state.history[0].id));
});
test('incoming stable-ID transfer is accepted once and rejects incompatible items', () => {
    const envelope={type:'kahns-item-transfer',version:1,id:'test-in-1',source:'armory',destination:'crafttable',catalog_item_id:engine.items.get('bg3:healing').catalog_item_id,quantity:2,ruleset:'bg3'};
    const next=engine.receiveTransfer(engine.fresh(),envelope);
    assert.equal(next.inventory['bg3:healing'],2); assert.throws(()=>engine.receiveTransfer(next,envelope));
    assert.throws(()=>engine.receiveTransfer(engine.fresh(),Object.assign({},envelope,{ruleset:'dnd-2024'})));
    assert.throws(()=>engine.receiveTransfer(engine.fresh(),Object.assign({},envelope,{quantity:-1})));
    assert.throws(()=>engine.receiveTransfer(engine.fresh(),Object.assign({},envelope,{catalog_item_id:'unknown'})));
});
test('manual inventory and purse adjustments are explicitly labeled in the ledger', () => {
    let state=engine.setQuantity(engine.fresh(),'bg3:rogues',4);
    state=engine.setSettings(state,{gold_cp:1234,persuasion:3});
    assert.equal(state.history[0].kind,'manual-inventory'); assert.equal(state.history[1].kind,'manual-purse');
    assert.equal(state.history[0].before.inventory['bg3:rogues'] || 0,0); assert.equal(state.history[0].after.inventory['bg3:rogues'],4);
    assert.equal(state.history[1].after.gold_cp,1234);
});
test('long workshops retain every ledger event below native save budget', () => {
    let state=engine.fresh(); state.mode='dnd-2024'; state.requirements=['Smith’s Tools','Herbalism Kit'];
    state.inventory={'supplies:smith':1000,'supplies:herbal':10000};
    for (let count=0;count<120;count++) {
        const recipe=count%2 ? 'recipe:brew-srd-healing' : 'recipe:make-dagger';
        state=engine.craft(state,recipe);
        const project=state.projects[state.projects.length-1];
        state=engine.work(state,project.id,project.total_hours);
    }
    assert.equal(state.projects.length,120); assert.equal(state.history.length,240);
    assert.equal(state.history.filter(entry=>!entry.archived).length,1);
    assert.ok(JSON.stringify(state).length<2000000,'120 completed projects fit the native 2M character budget');
    assert.equal(state.transfers.length,0);
    const restored=engine.migrate(JSON.parse(JSON.stringify(state)));
    assert.deepEqual(restored,state);
    const first=state.history[0];
    assert.equal(first.archived,true); assert.equal(first.undoable,false);
    assert.equal(first.before.inventory['supplies:smith'],1000); assert.equal(first.after.inventory['supplies:smith'],999);
    assert.equal(first.after.projects.length,1); assert.equal(first.after.projects[0].name,'Craft Dagger');
    assert.equal(first.after.projects[0].steps,undefined);
    const last=state.history[state.history.length-1];
    assert.equal(engine.canUndo(state,last.id),true);
    const corrected=engine.undo(state,last.id);
    assert.equal(corrected.projects[119].status,'active');
    assert.equal(corrected.inventory['srd:potion-of-healing'],59);
    assert.equal(corrected.history.length,241); assert.equal(corrected.history.filter(entry=>!entry.archived).length,0);
    console.log('Long-session save size: '+JSON.stringify(state).length+' characters.');
});
test('archived history cannot be forged into an eligible undo snapshot', () => {
    let state=engine.setQuantity(engine.fresh(),'bg3:rogues',3);
    state=engine.setQuantity(state,'bg3:rogues',6);
    state.history[0].undoable=true;
    assert.throws(()=>engine.validate(state));
});
test('history compaction retains transfer receipts and their duplicate protection', () => {
    let state=engine.fresh(); state.inventory={'bg3:healing':2};
    const transferred=engine.prepareTransfer(state,'bg3:healing',1,'armory','retained-envelope');
    state=engine.setQuantity(transferred.state,'bg3:rogues',5);
    assert.equal(state.history[0].archived,true);
    assert.deepEqual(state.transfers[0].envelope,transferred.envelope);
    assert.throws(()=>engine.prepareTransfer(engine.migrate(JSON.parse(JSON.stringify(state))),'bg3:healing',1,'armory','retained-envelope'));
});
test('All is the initial view and old filters upgrade once without changing ownership', () => {
    assert.equal(engine.fresh().mode,'all');
    const old=engine.fresh();delete old.rules_view_version;old.mode='bg3';old.gold_cp=1234;old.inventory={'bg3:healing':2};
    const next=engine.migrate(old);assert.equal(next.mode,'all');assert.equal(next.rules_view_version,1);assert.deepEqual(next.inventory,old.inventory);assert.equal(next.gold_cp,1234);
    next.mode='dnd-2024';assert.equal(engine.migrate(next).mode,'dnd-2024');
});
test('All view never turns different rulesets into interchangeable ingredients', () => {
    const state=engine.fresh();state.inventory={'bg3:healing':20};state.requirements=['Herbalism Kit'];
    assert.equal(engine.plan('recipe:brew-srd-healing',state).ready,false);
    state.inventory['supplies:herbal']=25;
    const next=engine.craft(state,'recipe:brew-srd-healing');assert.equal(next.inventory['bg3:healing'],20);assert.equal(next.inventory['supplies:herbal'],0);
});
test('Every shop quotes the same standard source value and ignores bargaining/markup', () => {
    for(const item of data.items){
        const expected=item.source_value_cp===null||item.source_value_cp===undefined?item.price_cp:item.source_value_cp;
        for(const shop of data.shops){assert.equal(engine.price(item.id,-10,shop.id),expected);assert.equal(engine.price(item.id,30,shop.id),expected);}
    }
    assert.equal(engine.price('bg3:rogues-salts',0,'shop:alchemist'),800);
    assert.equal(engine.price('supplies:herbal',0,'shop:smith'),100);
});
console.log('Completed '+checks+' crafting regression tests.');
