/* Shared crafting ledger. Quantities and money are integers; mutations return copies. */
(function (root) {
    'use strict';
    let serial = 0;
    const clone = value => JSON.parse(JSON.stringify(value));
    const own = (object, key) => Object.prototype.hasOwnProperty.call(object, key);
    function map(value, label) {
        if (!value || Object.getPrototypeOf(value) !== Object.prototype) throw Error(label + ' must be an object, not an array or null.');
        return value;
    }
    function integer(value, minimum, maximum) {
        if (!Number.isSafeInteger(value) || value < minimum || value > maximum) throw Error('Enter a whole number between ' + minimum + ' and ' + maximum + '.');
        return value;
    }
    function identity(value, label) {
        if (typeof value !== 'string' || !value.length || value.length > 240 || ['__proto__', 'constructor', 'prototype'].includes(value)) throw Error('Invalid ' + label + '.');
        return value;
    }
    function uid(prefix) { return prefix + ':' + Date.now() + ':' + (++serial); }
    function create(data) {
        const items = new Map(data.items.map(item => [item.id, item]));
        const recipes = new Map(data.recipes.map(recipe => [recipe.id, recipe]));
        const processes = new Map(data.processes.map(process => [process.id, process]));
        const producers = new Map();
        data.recipes.forEach(recipe => recipe.outputs.forEach(output => {
            if (!producers.has(output.item_id)) producers.set(output.item_id, []);
            producers.get(output.item_id).push(recipe);
        }));
        // Character proficiencies survive recipe-pack coverage changes.
        const standardRequirements = ['Arcana', 'Alchemist’s Supplies', 'Brewer’s Supplies', 'Calligrapher’s Supplies', 'Carpenter’s Tools', 'Cartographer’s Tools', 'Cobbler’s Tools', 'Cook’s Utensils', 'Glassblower’s Tools', 'Jeweler’s Tools', 'Leatherworker’s Tools', 'Mason’s Tools', 'Painter’s Supplies', 'Potter’s Tools', 'Smith’s Tools', 'Tinker’s Tools', 'Weaver’s Tools', 'Woodcarver’s Tools', 'Disguise Kit', 'Forgery Kit', 'Gaming Set', 'Herbalism Kit', 'Musical Instrument', 'Navigator’s Tools', 'Poisoner’s Kit', 'Thieves’ Tools', 'DM-approved shield crafting tool', 'DM-approved firearm enchanting tool'];
        const knownRequirements = new Set(data.recipes.reduce((all, row) => all.concat(row.requirements), standardRequirements));
        function fresh() {
            return {schema_version: 2, revision: 0, inventory: {}, gold_cp: 0, projects: [], purchases: {}, requirements: [], persuasion: 0, mode: 'all', rules_view_version: 1, plans: [], protected_items: [], history: [], transfers: [], basket: []};
        }
        function quantities(value, label) {
            map(value, label);
            for (const id of Object.keys(value)) {
                if (!items.has(id)) throw Error('Unknown item in ' + label + ': ' + id);
                integer(value[id], 0, 1000000);
            }
        }
        function optionsCheck(options) {
            map(options, 'Crafting preferences');
            if (options.physical_materials !== undefined && typeof options.physical_materials !== 'boolean') throw Error('Physical material confirmation must be true or false.');
            const choices = options.choices === undefined ? {} : map(options.choices, 'Ingredient choices');
            for (const tag of Object.keys(choices)) {
                identity(tag, 'ingredient category');
                if (!items.has(choices[tag]) || !items.get(choices[tag]).tags.includes(tag)) throw Error('This ingredient does not fit ' + tag + '.');
            }
        }
        function outputsCheck(outputs) {
            if (!Array.isArray(outputs) || !outputs.length) throw Error('A project must retain its promised outputs.');
            const ids = new Set();
            for (const output of outputs) {
                map(output, 'Project output');
                if (!items.has(output.item_id) || ids.has(output.item_id)) throw Error('Unknown or duplicate project output.');
                ids.add(output.item_id); integer(output.quantity, 1, 1000000);
            }
        }
        function projectsCheck(projects) {
            if (!Array.isArray(projects)) throw Error('Projects must be a list.');
            const ids = new Set();
            for (const project of projects) {
                map(project, 'Project'); identity(project.id, 'project ID');
                if (ids.has(project.id)) throw Error('Duplicate project ID.');
                ids.add(project.id);
                identity(project.recipe_id, 'project recipe ID');
                // A removed recipe can still complete its previously agreed snapshot.
                integer(project.total_hours, 1, 1000000000);
                integer(project.hours, 0, project.total_hours); integer(project.batches, 1, 999);
                integer(project.recipe_version, 1, 1000000000);
                if (!['bg3', 'dnd-2024'].includes(project.ruleset) || typeof project.content_version !== 'string' || typeof project.name !== 'string') throw Error('Project terms are incomplete.');
                if (!['active', 'complete'].includes(project.status) || (project.status === 'complete') !== (project.hours === project.total_hours)) throw Error('Project completion state is inconsistent.');
                outputsCheck(project.outputs);
                if (project.outputs.some(output => items.get(output.item_id).ruleset !== project.ruleset)) throw Error('Project output ruleset mismatch.');
                if (!Array.isArray(project.process_ids) || !Array.isArray(project.steps)) throw Error('Project process snapshot is missing.');
            }
        }
        function purchaseCheck(purchases) {
            map(purchases, 'Purchase history');
            for (const key of Object.keys(purchases)) {
                if (!/^\d{4}-\d{2}-\d{2}\|[^|]+\|[^|]+$/.test(key)) throw Error('Invalid purchase receipt key.');
                integer(purchases[key], 0, 1000000);
            }
        }
        function basketCheck(lines) {
            if (!Array.isArray(lines) || lines.length > 1000) throw Error('Purchase basket must be a list of at most 1,000 lines.');
            for (const line of lines) {
                map(line, 'Basket line');
                if (!items.has(line.item_id) || !data.shops.some(shop => shop.id === line.shop_id)) throw Error('Unknown shop or item in basket.');
                integer(line.quantity, 1, 1000000);
            }
        }
        function snapshot(state) { return clone({inventory: state.inventory, gold_cp: state.gold_cp, projects: state.projects, purchases: state.purchases}); }
        function projectSummary(project) {
            return {id: project.id, name: project.name, hours: project.hours, total_hours: project.total_hours, status: project.status};
        }
        function summariesCheck(projects) {
            if (!Array.isArray(projects)) throw Error('Archived projects must be a list.');
            const ids = new Set();
            for (const project of projects) {
                map(project, 'Archived project'); identity(project.id, 'archived project ID');
                if (ids.has(project.id) || typeof project.name !== 'string') throw Error('Invalid archived project.');
                ids.add(project.id); integer(project.total_hours, 1, 1000000000); integer(project.hours, 0, project.total_hours);
                if (!['active','complete'].includes(project.status) || (project.status === 'complete') !== (project.hours === project.total_hours)) throw Error('Archived project completion state is inconsistent.');
            }
        }
        function snapshotCheck(value, archived) {
            map(value, 'History snapshot'); quantities(value.inventory, 'History inventory'); integer(value.gold_cp, 0, 100000000000);
            if (archived) summariesCheck(value.projects); else projectsCheck(value.projects);
            purchaseCheck(value.purchases);
        }
        function compactEntry(entry) {
            if (entry.archived) return;
            const before = entry.before, after = entry.after;
            const keys = new Set(Object.keys(before.inventory).concat(Object.keys(after.inventory)));
            const priorInventory = {}, nextInventory = {};
            keys.forEach(id => {
                const prior = before.inventory[id] || 0, next = after.inventory[id] || 0;
                if (prior !== next) { priorInventory[id] = prior; nextInventory[id] = next; }
            });
            const projectIds = new Set(before.projects.concat(after.projects).map(project => project.id));
            const priorProjects = [], nextProjects = [];
            projectIds.forEach(id => {
                const prior = before.projects.find(project => project.id === id), next = after.projects.find(project => project.id === id);
                if (JSON.stringify(prior) === JSON.stringify(next)) return;
                if (prior) priorProjects.push(projectSummary(prior));
                if (next) nextProjects.push(projectSummary(next));
            });
            const purchaseKeys = new Set(Object.keys(before.purchases).concat(Object.keys(after.purchases)));
            const priorPurchases = {}, nextPurchases = {};
            purchaseKeys.forEach(key => {
                const prior = before.purchases[key] || 0, next = after.purchases[key] || 0;
                if (prior !== next) { priorPurchases[key] = prior; nextPurchases[key] = next; }
            });
            entry.before = {inventory: priorInventory, gold_cp: before.gold_cp, projects: priorProjects, purchases: priorPurchases};
            entry.after = {inventory: nextInventory, gold_cp: after.gold_cp, projects: nextProjects, purchases: nextPurchases};
            entry.archived = true; entry.undoable = false;
        }
        function compactHistory(state) {
            const last = state.history[state.history.length - 1];
            for (const entry of state.history) {
                const eligible = entry === last && !entry.archived && entry.undoable && !entry.reversed && JSON.stringify(snapshot(state)) === JSON.stringify(entry.after);
                if (!eligible) compactEntry(entry);
            }
            return state;
        }
        function validate(state) {
            map(state, 'Workshop save');
            if (state.schema_version !== 2) throw Error('This save format is unsupported. Import a supported Crafttable backup.');
            integer(state.revision, 0, 1000000000); integer(state.gold_cp, 0, 100000000000); integer(state.persuasion, -10, 30);
            if (!['all', 'bg3', 'dnd-2024'].includes(state.mode)) throw Error('Unknown rule mode.');
            if (state.rules_view_version !== undefined && state.rules_view_version !== 1) throw Error('Unknown rules view version.');
            quantities(state.inventory, 'Inventory'); purchaseCheck(state.purchases); projectsCheck(state.projects);
            if (!Array.isArray(state.requirements) || new Set(state.requirements).size !== state.requirements.length || state.requirements.some(value => !knownRequirements.has(value))) throw Error('Unknown or duplicate tool/proficiency.');
            if (!Array.isArray(state.protected_items) || new Set(state.protected_items).size !== state.protected_items.length || state.protected_items.some(id => !items.has(id))) throw Error('Invalid protected items.');
            if (!Array.isArray(state.plans)) throw Error('Crafting plans must be a list.');
            const planIds = new Set();
            for (const goal of state.plans) {
                map(goal, 'Crafting plan'); identity(goal.id, 'plan ID');
                if (planIds.has(goal.id) || !recipes.has(goal.recipe_id)) throw Error('Duplicate plan or unavailable recipe.');
                planIds.add(goal.id); integer(goal.batches, 1, 999); optionsCheck(goal.options);
            }
            basketCheck(state.basket);
            if (!Array.isArray(state.history) || !Array.isArray(state.transfers)) throw Error('Workshop history must be a list.');
            const historyIds = new Set();
            for (const entry of state.history) {
                map(entry, 'History entry'); identity(entry.id, 'history ID');
                if (historyIds.has(entry.id) || typeof entry.kind !== 'string' || typeof entry.label !== 'string' || typeof entry.undoable !== 'boolean') throw Error('Invalid history entry.');
                if (entry.archived !== undefined && typeof entry.archived !== 'boolean') throw Error('Invalid history archive marker.');
                if (entry.archived && entry.undoable) throw Error('An archived event cannot be reversed.');
                historyIds.add(entry.id); snapshotCheck(entry.before, entry.archived); snapshotCheck(entry.after, entry.archived);
            }
            const receipts = new Set();
            for (const receipt of state.transfers) {
                map(receipt, 'Transfer receipt'); identity(receipt.id, 'transfer ID');
                if (receipts.has(receipt.id) || !['sent','received'].includes(receipt.direction)) throw Error('Duplicate or invalid transfer receipt.');
                receipts.add(receipt.id);
                const expectedDestination = receipt.direction === 'sent' ? 'armory' : 'crafttable';
                transferCheck(receipt.envelope, expectedDestination);
                if (receipt.id !== receipt.envelope.id) throw Error('Transfer receipt identity mismatch.');
            }
            return state;
        }
        function projectSnapshot(recipe, batches, totalHours, operations) {
            return {recipe_version: recipe.version, content_version: data.content_version, ruleset: recipe.ruleset, name: recipe.name,
                outputs: recipe.outputs.map(output => ({item_id: output.item_id, quantity: output.quantity * batches})),
                process_ids: operations.map(op => recipes.get(op.recipe_id).process_id),
                steps: operations.map(op => ({recipe_name: recipes.get(op.recipe_id).name, batches: op.batches, steps: clone(processes.get(recipes.get(op.recipe_id).process_id).steps)}))};
        }
        function migrate(saved) {
            map(saved, 'Workshop save');
            if (saved.schema_version === 2) {
                const next = validate(clone(saved));
                if (next.rules_view_version === undefined) { next.mode = 'all'; next.rules_view_version = 1; }
                return validate(compactHistory(next));
            }
            if (saved.schema_version !== 1) throw Error('Unsupported backup version.');
            quantities(saved.inventory, 'Inventory'); purchaseCheck(saved.purchases);
            if (!Array.isArray(saved.projects) || !Array.isArray(saved.requirements)) throw Error('Malformed legacy workshop.');
            const next = Object.assign(fresh(), clone(saved), {schema_version: 2, mode: 'all', rules_view_version: 1, plans: [], protected_items: [], history: [], transfers: [], basket: []});
            next.requirements = next.requirements.map(value => value === 'Woodcarver’s Tools' && !knownRequirements.has(value) ? 'Smith’s Tools' : value);
            next.requirements = [...new Set(next.requirements)];
            next.projects = next.projects.map(project => {
                const recipe = recipes.get(project.recipe_id);
                if (!recipe) throw Error('An old project recipe is unavailable; keep the old backup for migration.');
                return Object.assign({}, project, projectSnapshot(recipe, project.batches, project.total_hours, [{recipe_id: recipe.id, batches: project.batches}]), {migration_note: 'Legacy project adopted the recipe terms installed during migration; no original output snapshot existed.'});
            });
            return validate(next);
        }
        function finish(before, next, kind, label, details, undoable = true) {
            validate(before);
            next.history.push({id: uid('event'), kind, label, date: new Date().toISOString(), details: details || {}, before: snapshot(before), after: snapshot(next), undoable});
            return validate(compactHistory(next));
        }
        function plan(recipeId, state, batches = 1, options = {}, reservationOverride) {
            integer(batches, 1, 999); optionsCheck(options);
            const recipe = recipes.get(recipeId);
            if (!recipe) throw Error('Recipe unavailable.');
            quantities(state.inventory, 'Inventory');
            const protectedIds = new Set(state.protected_items || []);
            const heldReservations = reservationOverride === undefined ? (state.plans && state.plans.length ? planAll(state).reserved : {}) : reservationOverride;
            const stock = clone(state.inventory), original = clone(state.inventory), reserved = {}, missing = {}, used = {}, operations = [], requirements = new Set();
            Object.keys(heldReservations).forEach(id => { stock[id] = Math.max(0, (stock[id] || 0) - heldReservations[id]); original[id] = stock[id]; });
            protectedIds.forEach(id => { stock[id] = 0; original[id] = 0; });
            let hours = 0, physicalRequired = false;
            function addMissing(itemId, quantity) { if (quantity) missing[itemId] = (missing[itemId] || 0) + quantity; }
            function eligible(tag, current) {
                let choices = data.items.filter(item => item.ruleset === current.ruleset && item.tags.includes(tag));
                if (own(options.choices || {}, tag)) {
                    choices = choices.filter(item => item.id === options.choices[tag]);
                    if (!choices.length) throw Error('Chosen ingredient crosses the recipe ruleset or category.');
                }
                return choices;
            }
            function potential(itemId, prior = new Set()) {
                const held = stock[itemId] || 0;
                if (prior.has(itemId)) return held;
                const path = new Set(prior); path.add(itemId);
                const producer = (producers.get(itemId) || []).find(row => row.ruleset === recipe.ruleset);
                if (!producer || !producer.inputs.length) return held;
                const possible = producer.inputs.map(input => {
                    const quantity = input.item_id ? potential(input.item_id, path) : eligible(input.tag, producer).reduce((sum, item) => sum + potential(item.id, path), 0);
                    return Math.floor(quantity / input.quantity);
                });
                return held + Math.min(...possible) * producer.outputs.find(row => row.item_id === itemId).quantity;
            }
            function take(itemId, quantity, path) {
                if (!quantity) return;
                const held = Math.min(stock[itemId] || 0, quantity);
                stock[itemId] = (stock[itemId] || 0) - held; used[itemId] = (used[itemId] || 0) + held;
                const originalHeld = Math.min(original[itemId] || 0, held);
                original[itemId] = (original[itemId] || 0) - originalHeld;
                if (originalHeld) reserved[itemId] = (reserved[itemId] || 0) + originalHeld;
                const remaining = quantity - held;
                if (!remaining) return;
                const producer = (producers.get(itemId) || []).find(row => row.ruleset === recipe.ruleset && !path.has(row.id));
                if (producer) {
                    const output = producer.outputs.find(row => row.item_id === itemId);
                    run(producer, Math.ceil(remaining / output.quantity), path);
                    stock[itemId] -= remaining;
                    used[itemId] = (used[itemId] || 0) + remaining;
                } else addMissing(itemId, remaining);
            }
            function run(current, count, prior) {
                if (prior.has(current.id)) throw Error('Recipe dependency cycle.');
                const path = new Set(prior); path.add(current.id);
                current.requirements.forEach(value => requirements.add(value));
                if ((current.ruleset === 'dnd-2024' && !current.inputs.length) || current.physical_materials_required) physicalRequired = true;
                const inputs = current.inputs.slice().sort((a,b) => Number(Boolean(a.tag)) - Number(Boolean(b.tag)));
                for (const input of inputs) {
                    const needed = input.quantity * count;
                    if (input.item_id) { take(input.item_id, needed, path); continue; }
                    const choices = eligible(input.tag, current);
                    choices.sort((a,b) => (stock[b.id] || 0) - (stock[a.id] || 0) || a.price_cp-b.price_cp || a.id.localeCompare(b.id));
                    if (!choices.length) throw Error('No ingredient fits ' + input.tag);
                    let left = needed;
                    for (const choice of choices) {
                        const amount = Math.min(left, stock[choice.id] || 0); take(choice.id, amount, path); left -= amount;
                    }
                    if (left) {
                        choices.sort((a,b) => potential(b.id)-potential(a.id) || a.price_cp-b.price_cp || a.id.localeCompare(b.id));
                        for (const choice of choices) {
                            const amount = Math.min(left, potential(choice.id)); take(choice.id, amount, path); left -= amount;
                            if (!left) break;
                        }
                        if (left) take(choices[0].id, left, path);
                    }
                }
                hours += processes.get(current.process_id).duration_hours * count;
                operations.push({recipe_id: current.id, batches: count});
                current.outputs.forEach(output => { stock[output.item_id] = (stock[output.item_id] || 0) + output.quantity * count; });
            }
            run(recipe, batches, new Set());
            Object.keys(heldReservations).forEach(id => { if (!protectedIds.has(id)) stock[id] = (stock[id] || 0) + heldReservations[id]; });
            protectedIds.forEach(id => { stock[id] = (stock[id] || 0) + (state.inventory[id] || 0); });
            const unmet = [...requirements].filter(value => !state.requirements.includes(value));
            if (physicalRequired && !options.physical_materials) unmet.push('Suitable physical materials confirmed for this batch');
            return {inventory: stock, missing, used, consumed: reserved, reserved, operations, hours, requirements: [...requirements], unmet,
                physical_materials_required: physicalRequired, ready: !Object.keys(missing).length && !unmet.length};
        }
        function savePlan(state, recipeId, batches = 1, options = {}, id) {
            validate(state); plan(recipeId, state, batches, options);
            const next = clone(state);
            if (id) {
                const index = next.plans.findIndex(goal => goal.id === id);
                if (index < 0) throw Error('Saved plan unavailable.');
                next.plans[index] = {id, recipe_id: recipeId, batches, options: clone(options)};
            } else next.plans.push({id: uid('plan'), recipe_id: recipeId, batches, options: clone(options)});
            return validate(next);
        }
        function removePlan(state, id) {
            validate(state); const next = clone(state);
            if (!next.plans.some(goal => goal.id === id)) throw Error('Saved plan unavailable.');
            next.plans = next.plans.filter(goal => goal.id !== id); return next;
        }
        function planAll(state) {
            validate(state); const available = clone(state.inventory), missing = {}, reserved = {}, rows = []; let hours = 0;
            for (const goal of state.plans) {
                const result = plan(goal.recipe_id, Object.assign({}, state, {inventory: available}), goal.batches, goal.options, {});
                rows.push(Object.assign({}, goal, result)); hours += result.hours;
                Object.keys(result.missing).forEach(id => { missing[id] = (missing[id] || 0) + result.missing[id]; });
                Object.keys(result.reserved).forEach(id => { available[id] -= result.reserved[id]; reserved[id] = (reserved[id] || 0) + result.reserved[id]; });
            }
            return {rows, missing, hours, reserved};
        }
        function craft(state, recipeId, batches = 1, options = {}, reservationOverride) {
            validate(state); const result = plan(recipeId, state, batches, options, reservationOverride);
            if (!result.ready) throw Error('Gather the missing supplies and confirm the required tools and physical materials first.');
            const next = clone(state), recipe = recipes.get(recipeId); next.inventory = result.inventory;
            if (result.hours) {
                recipe.outputs.forEach(row => { next.inventory[row.item_id] -= row.quantity*batches; });
                next.projects.push(Object.assign({id: uid('project'), recipe_id: recipeId, batches, total_hours: result.hours, hours: 0, status: 'active'}, projectSnapshot(recipe,batches,result.hours,result.operations)));
            }
            return finish(state,next,result.hours ? 'project-start' : 'craft',recipe.name + ' × ' + batches,{recipe_id:recipeId,batches,operations:result.operations});
        }
        function craftSavedPlan(state, id) {
            validate(state);
            const index = state.plans.findIndex(goal => goal.id === id);
            if (index < 0) throw Error('Saved plan unavailable.');
            const goal = state.plans[index], reservations = planAll(state), held = {};
            reservations.rows.slice(0,index).forEach(row => Object.keys(row.reserved).forEach(itemId => { held[itemId] = (held[itemId] || 0) + row.reserved[itemId]; }));
            if (!reservations.rows[index].ready) throw Error('Gather supplies and requirements, or release earlier plans that reserve these ingredients.');
            const next = craft(state,goal.recipe_id,goal.batches,goal.options,held);
            next.plans = next.plans.filter(row => row.id !== id); return validate(next);
        }
        function work(state, projectId, hours) {
            validate(state); const next = clone(state), project = next.projects.find(row => row.id === projectId);
            if (!project || project.status !== 'active') throw Error('This project has already finished.');
            integer(hours,1,project.total_hours-project.hours); project.hours += hours;
            if (project.hours === project.total_hours) {
                project.status = 'complete'; project.outputs.forEach(row => {next.inventory[row.item_id] = (next.inventory[row.item_id] || 0)+row.quantity;});
            }
            return finish(state,next,project.status === 'complete' ? 'project-complete' : 'project-work',project.name + ' · ' + hours + ' work hours',{project_id:projectId,hours});
        }
        function hash(text) { let value=2166136261; for(let index=0;index<text.length;index++) value=Math.imul(value ^ text.charCodeAt(index),16777619); return value>>>0; }
        function stock(shopId,date) {
            if (typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(date)) throw Error('Use an ISO calendar date.');
            const shop=data.shops.find(row=>row.id===shopId); if(!shop) throw Error('Shop unavailable.');
            const rows=data.items.filter(item=>item.tags.some(tag=>shop.tags.includes(tag))).map(item=>({item_id:item.id,quantity:shop.core_quantity}));
            const rotating=data.items.filter(item=>!rows.some(row=>row.item_id===item.id)).sort((a,b)=>hash(date+shopId+a.id)-hash(date+shopId+b.id) || a.id.localeCompare(b.id));
            rotating.slice(0,1+hash(date+shopId)%3).forEach(item=>rows.push({item_id:item.id,quantity:1+hash(date+item.id)%3,special:true})); return rows;
        }
        function price(itemId,persuasion,shopId) {
            if (!items.has(itemId)) throw Error('Item unavailable.');
            if (shopId && !data.shops.some(row=>row.id===shopId)) throw Error('Shop unavailable.');
            // Published reference value when available; otherwise the guide's estimate.
            // Legacy Persuasion/merchant metadata stays readable but does not alter prices.
            const item=items.get(itemId);
            return item.source_value_cp === null || item.source_value_cp === undefined ? item.price_cp : item.source_value_cp;
        }
        function quoteBasket(state,lines,date) {
            validate(state); basketCheck(lines); const grouped=new Map();
            lines.forEach(line=>{const key=line.shop_id+'|'+line.item_id; if(!grouped.has(key)) grouped.set(key,clone(line)); else grouped.get(key).quantity+=line.quantity;});
            let total=0; const quoted=[];
            for(const line of grouped.values()) {
                integer(line.quantity,1,1000000);
                const row=stock(line.shop_id,date).find(stockRow=>stockRow.item_id===line.item_id),key=date+'|'+line.shop_id+'|'+line.item_id;
                const remaining=row ? row.quantity-(state.purchases[key] || 0) : 0;
                if(!row || line.quantity>remaining) throw Error(items.get(line.item_id).name+' has only '+remaining+' left at this shop today.');
                const unit=price(line.item_id,state.persuasion,line.shop_id),cost=unit*line.quantity; total+=cost;
                quoted.push(Object.assign({},line,{unit_price_cp:unit,cost_cp:cost,remaining}));
            }
            integer(total,0,100000000000); return {lines:quoted,total_cp:total,affordable:total<=state.gold_cp,ready:quoted.length>0 && total<=state.gold_cp,date};
        }
        function checkout(state,lines,date) {
            const quote=quoteBasket(state,lines,date);
            if(!quote.lines.length) throw Error('Add supplies to the basket first.');
            if(!quote.affordable) throw Error('You need more gold for this purchase.');
            const next=clone(state); next.gold_cp-=quote.total_cp;
            quote.lines.forEach(line=>{const key=date+'|'+line.shop_id+'|'+line.item_id; next.inventory[line.item_id]=(next.inventory[line.item_id] || 0)+line.quantity; next.purchases[key]=(next.purchases[key] || 0)+line.quantity;});
            next.basket=[];
            return finish(state,next,'purchase','Bought '+quote.lines.length+' supply line'+(quote.lines.length===1?'':'s'),quote);
        }
        function purchase(state,shopId,itemId,quantity,date) { return checkout(state,[{shop_id:shopId,item_id:itemId,quantity}],date); }
        function setQuantity(state,itemId,quantity) {
            validate(state); if(!items.has(itemId)) throw Error('Item unavailable.'); integer(quantity,0,1000000);
            const next=clone(state); next.inventory[itemId]=quantity;
            return finish(state,next,'manual-inventory','Manual quantity · '+items.get(itemId).name,{item_id:itemId,quantity});
        }
        function setSettings(state,settings) {
            validate(state); map(settings,'Workshop settings'); const next=clone(state);
            for(const key of ['gold_cp','persuasion','requirements','mode']) if(own(settings,key)) next[key]=clone(settings[key]);
            validate(next);
            if(next.gold_cp!==state.gold_cp) return finish(state,next,'manual-purse','Manual purse adjustment',{});
            return next;
        }
        function setProtected(state,itemId,protectedValue) {
            validate(state); if(!items.has(itemId) || typeof protectedValue!=='boolean') throw Error('Invalid protection preference.');
            const next=clone(state); next.protected_items=next.protected_items.filter(id=>id!==itemId); if(protectedValue) next.protected_items.push(itemId); return next;
        }
        function canUndo(state,historyId) {
            const last=state.history[state.history.length-1];
            return Boolean(last && last.id===historyId && !last.archived && last.undoable && !last.reversed && JSON.stringify(snapshot(state))===JSON.stringify(last.after));
        }
        function undo(state,historyId) {
            validate(state); if(!canUndo(state,historyId)) throw Error('Only the latest unchanged transaction can be reversed. Transfers cannot be reversed here.');
            const last=state.history[state.history.length-1],next=clone(state);
            Object.assign(next,clone(last.before)); next.history[next.history.length-1].reversed=true;
            return finish(state,next,'correction','Reversed · '+last.label,{reverses:historyId},false);
        }
        function transferCheck(envelope,destination) {
            map(envelope,'Item transfer');
            if(envelope.type!=='kahns-item-transfer' || envelope.version!==1 || envelope.destination!==destination || !['armory','crafttable'].includes(envelope.source) || envelope.source===destination) throw Error('This transfer is for a different app or format.');
            identity(envelope.id,'transfer ID'); identity(envelope.catalog_item_id,'catalog item ID'); integer(envelope.quantity,1,1000000);
            const item=data.items.find(row=>row.catalog_item_id===envelope.catalog_item_id && row.ruleset===envelope.ruleset);
            if(!item) throw Error('This item or ruleset is not supported by the installed Crafttable pack.');
            return item;
        }
        function prepareTransfer(state,itemId,quantity,destination,receiptId) {
            validate(state); integer(quantity,1,1000000);
            const item=items.get(itemId);
            if(destination!=='armory' || !item || !item.catalog_item_id) throw Error('This item has no Arms and Equipment counterpart.');
            const reserved = planAll(state).reserved[itemId] || 0;
            if(quantity>(state.inventory[itemId] || 0)-reserved) throw Error('You do not own that unreserved quantity.');
            if(state.protected_items.includes(itemId)) throw Error('Unprotect this item before transferring it.');
            const id=identity(receiptId || uid('transfer'),'transfer ID');
            if(state.transfers.some(receipt=>receipt.id===id)) throw Error('This transfer receipt already exists.');
            const envelope={type:'kahns-item-transfer',version:1,id,source:'crafttable',destination,catalog_item_id:item.catalog_item_id,quantity,ruleset:item.ruleset};
            const next=clone(state); next.inventory[itemId]-=quantity; next.transfers.push({id,direction:'sent',envelope:clone(envelope)});
            return {state:finish(state,next,'transfer-out','Sent to Arms and Equipment · '+item.name,{envelope},false),envelope};
        }
        function receiveTransfer(state,envelope) {
            validate(state); const item=transferCheck(envelope,'crafttable');
            if(state.transfers.some(receipt=>receipt.id===envelope.id)) throw Error('This transfer has already been accepted.');
            const next=clone(state); next.inventory[item.id]=(next.inventory[item.id] || 0)+envelope.quantity; next.transfers.push({id:envelope.id,direction:'received',envelope:clone(envelope)});
            return finish(state,next,'transfer-in','Received from Arms and Equipment · '+item.name,{envelope},false);
        }
        return {fresh,validate,migrate,plan,craft,work,stock,price,purchase,savePlan,removePlan,planAll,craftSavedPlan,quoteBasket,checkout,setQuantity,setSettings,setProtected,undo,canUndo,prepareTransfer,receiveTransfer,items,recipes,processes};
    }
    root.CraftEngine={create};
    if(typeof module!=='undefined') module.exports={create};
})(typeof globalThis!=='undefined'?globalThis:window);
