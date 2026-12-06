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
        const modifications = new Map((data.modifications || []).map(definition => [definition.id, definition]));
        const producers = new Map();
        data.recipes.forEach(recipe => recipe.outputs.forEach(output => {
            if (!producers.has(output.item_id)) producers.set(output.item_id, []);
            producers.get(output.item_id).push(recipe);
        }));
        // Character proficiencies survive recipe-pack coverage changes.
        const standardRequirements = ['Arcana', 'Alchemist’s Supplies', 'Brewer’s Supplies', 'Calligrapher’s Supplies', 'Carpenter’s Tools', 'Cartographer’s Tools', 'Cobbler’s Tools', 'Cook’s Utensils', 'Glassblower’s Tools', 'Jeweler’s Tools', 'Leatherworker’s Tools', 'Mason’s Tools', 'Painter’s Supplies', 'Potter’s Tools', 'Smith’s Tools', 'Tinker’s Tools', 'Weaver’s Tools', 'Woodcarver’s Tools', 'Disguise Kit', 'Forgery Kit', 'Gaming Set', 'Herbalism Kit', 'Musical Instrument', 'Navigator’s Tools', 'Poisoner’s Kit', 'Thieves’ Tools', 'DM-approved shield crafting tool', 'DM-approved firearm enchanting tool'];
        const knownRequirements = new Set((data.modifications || []).reduce((all, row) => all.concat(row.requirements), data.recipes.reduce((all, row) => all.concat(row.requirements), standardRequirements)));
        (data.modifications || []).forEach(definition => modificationTermsCheck(modificationSnapshot(definition)));
        function fresh() {
            return {schema_version: 3, revision: 0, inventory: {}, gold_cp: 0, projects: [], purchases: {}, requirements: [], persuasion: 0, mode: 'all', rules_view_version: 1, plans: [], protected_items: [], history: [], transfers: [], basket: [], equipment_instances: [], equipment_projects: []};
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
        function textValue(value, label, maximum, allowEmpty) {
            if (typeof value !== 'string' || value.length > maximum || (!allowEmpty && !value.trim())) throw Error('Invalid ' + label + '.');
            // Check visibility without removing joiners from valid international names.
            // Explicit ranges keep this compatible with older Android WebViews.
            if (label === 'equipment label' && !value.replace(/[\s\u0000-\u001f\u007f-\u009f\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e\u2060-\u206f\u2800\u3164\ufe00-\ufe0f\ufeff\uffa0]/g, '').replace(/\udb40[\udc00-\udfff]/g, '')) throw Error('Give this armor piece a visible name.');
        }
        function isArmor(item) {
            if (!item || item.ruleset !== 'dnd-2024') return false;
            if (item.equipment_profile && item.equipment_profile.kind === 'armor' && item.equipment_profile.category !== 'shield') return true;
            return /_(padded-armor|leather-armor|studded-leather-armor|hide-armor|chain-shirt|scale-mail|breastplate|half-plate-armor|ring-mail|chain-mail|splint-armor|plate-armor)(-plus-[123])?$/.test(item.catalog_item_id || '');
        }
        function modificationSnapshot(definition) {
            const terms = clone(definition);
            terms.definition_id = definition.id; terms.definition_version = definition.version;
            terms.content_version = data.content_version;
            terms.source_urls = terms.source_urls || [terms.source_url];
            return terms;
        }
        function modificationTermsCheck(terms) {
            map(terms, 'Modification agreement'); identity(terms.definition_id, 'modification definition');
            integer(terms.definition_version, 1, 1000000000);
            if (terms.id !== terms.definition_id || terms.version !== terms.definition_version) throw Error('Modification version identity mismatch.');
            textValue(terms.name, 'modification name', 160); textValue(terms.content_version, 'modification content version', 160);
            integer(terms.duration_hours, 1, 1000000); integer(terms.price_delta_cp, 0, 100000000000);
            if (typeof terms.weight_delta_lb !== 'number' || !Number.isFinite(terms.weight_delta_lb) || terms.weight_delta_lb < 0 || terms.weight_delta_lb > 10000) throw Error('Invalid modification weight.');
            if (!Array.isArray(terms.compatible_item_ids) || !terms.compatible_item_ids.length || new Set(terms.compatible_item_ids).size !== terms.compatible_item_ids.length || terms.compatible_item_ids.some(id => !isArmor(items.get(id)))) throw Error('Invalid modification armor compatibility.');
            if (!Array.isArray(terms.requirements) || new Set(terms.requirements).size !== terms.requirements.length || terms.requirements.some(value => typeof value !== 'string' || !value.trim())) throw Error('Invalid modification proficiency requirements.');
            if (!Array.isArray(terms.inputs) || !terms.inputs.length) throw Error('Modification requires real materials.');
            const ids = new Set();
            terms.inputs.forEach(input => { map(input, 'Modification material'); if (!items.has(input.item_id) || ids.has(input.item_id) || items.get(input.item_id).ruleset !== 'dnd-2024') throw Error('Invalid modification material.'); ids.add(input.item_id); integer(input.quantity, 1, 1000000); });
            if (!Array.isArray(terms.rules) || !terms.rules.length || terms.rules.length > 30) throw Error('Modification rules are missing.');
            terms.rules.forEach(rule => {map(rule, 'Modification rule'); textValue(rule.title, 'rule title', 160); textValue(rule.text, 'rule text', 12000);});
            if (!Array.isArray(terms.steps) || !terms.steps.length || terms.steps.length > 30) throw Error('Modification process is missing.');
            terms.steps.forEach((step,index) => {map(step, 'Modification step'); if (step.order !== index + 1) throw Error('Invalid modification step order.'); textValue(step.text, 'step text', 12000);});
            if (typeof terms.source_url !== 'string' || !/^https:\/\//.test(terms.source_url)) throw Error('Modification source is missing.');
            if (!Array.isArray(terms.source_urls) || !terms.source_urls.length || terms.source_urls.length > 20 || new Set(terms.source_urls).size !== terms.source_urls.length || terms.source_urls.some(url => typeof url !== 'string' || !/^https:\/\//.test(url)) || !terms.source_urls.includes(terms.source_url)) throw Error('Invalid modification source links.');
            textValue(terms.changes, 'modification adaptation notes', 12000);
        }
        function equipmentCheck(instances, projects, archived) {
            if (!Array.isArray(instances) || instances.length > 500 || !Array.isArray(projects) || projects.length > 1000) throw Error('Invalid equipment collections.');
            const ids = new Set(), projectIds = new Set(), active = new Set();
            instances.forEach(instance => {
                map(instance, 'Equipment instance'); identity(instance.id, 'equipment instance');
                if (ids.has(instance.id) || !isArmor(items.get(instance.item_id))) throw Error('Unknown or duplicate owned armor instance.');
                ids.add(instance.id); textValue(instance.label, 'equipment label', 120); textValue(instance.notes, 'equipment notes', 2000, true);
                if (!Array.isArray(instance.modifications) || instance.modifications.length > 20) throw Error('Invalid installed modifications.');
                const installed = new Set();
                instance.modifications.forEach(mod => {
                    if (archived) {
                        map(mod,'Archived modification'); identity(mod.definition_id,'archived modification'); integer(mod.definition_version,1,1000000000); textValue(mod.name,'archived modification name',160);
                    } else modificationTermsCheck(mod);
                    identity(mod.project_id, 'installation project'); textValue(mod.installed_at, 'installation date', 80);
                    if (installed.has(mod.definition_id) || (!archived && !mod.compatible_item_ids.includes(instance.item_id))) throw Error('Duplicate or incompatible installed modification.');
                    installed.add(mod.definition_id);
                });
            });
            projects.forEach(project => {
                map(project, 'Equipment project'); identity(project.id, 'equipment project'); identity(project.instance_id, 'target equipment');
                if (projectIds.has(project.id)) throw Error('Duplicate equipment project.'); projectIds.add(project.id);
                textValue(project.name, 'equipment project name', 300);
                if (archived) {map(project.terms,'Archived modification terms');identity(project.terms.definition_id,'archived definition');integer(project.terms.definition_version,1,1000000000);textValue(project.terms.name,'archived modification name',160);} else modificationTermsCheck(project.terms);
                integer(project.total_hours, 1, 1000000); integer(project.hours, 0, project.total_hours);
                if ((!archived && project.total_hours !== project.terms.duration_hours) || !['active','complete'].includes(project.status) || (project.status === 'complete') !== (project.hours === project.total_hours)) throw Error('Invalid equipment project progress.');
                const instance = instances.find(row => row.id === project.instance_id);
                if (!archived && (!instance || !project.terms.compatible_item_ids.includes(instance.item_id))) throw Error('Equipment project target is missing or incompatible.');
                if (project.status === 'active') {
                    if (active.has(project.instance_id)) throw Error('Equipment is already reserved for another modification.'); active.add(project.instance_id);
                    if (instance && instance.modifications.some(mod => mod.definition_id === project.terms.definition_id)) throw Error('Modification is already installed.');
                } else if (!archived && !instance.modifications.some(mod => mod.project_id === project.id && JSON.stringify(modificationAgreement(mod)) === JSON.stringify(project.terms))) throw Error('Completed equipment agreement lacks its installed modification.');
            });
            if (!archived) instances.forEach(instance => instance.modifications.forEach(mod => {
                if (!projects.some(project => project.id === mod.project_id && project.instance_id === instance.id && project.status === 'complete')) throw Error('Installed modification has no completed agreement.');
            }));
        }
        function modificationAgreement(installed) {
            const terms = clone(installed); delete terms.project_id; delete terms.installed_at; return terms;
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
        function snapshot(state) { return clone({inventory: state.inventory, gold_cp: state.gold_cp, projects: state.projects, purchases: state.purchases, equipment_instances: state.equipment_instances, equipment_projects: state.equipment_projects}); }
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
            equipmentCheck(value.equipment_instances, value.equipment_projects, archived);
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
            function equipmentDelta(key, prior, next) {
                const changed = new Set(prior.concat(next).map(row => row.id).filter(id => JSON.stringify(prior.find(row => row.id === id)) !== JSON.stringify(next.find(row => row.id === id))));
                function summary(row) {
                    if (key === 'instances') return {id:row.id,item_id:row.item_id,label:row.label,notes:row.notes,modifications:row.modifications.map(mod=>({definition_id:mod.definition_id,definition_version:mod.definition_version,name:mod.name,project_id:mod.project_id,installed_at:mod.installed_at,weight_delta_lb:mod.weight_delta_lb,price_delta_cp:mod.price_delta_cp}))};
                    return {id:row.id,instance_id:row.instance_id,name:row.name,hours:row.hours,total_hours:row.total_hours,status:row.status,terms:{definition_id:row.terms.definition_id,definition_version:row.terms.definition_version,name:row.terms.name}};
                }
                return [prior.filter(row => changed.has(row.id)).map(summary), next.filter(row => changed.has(row.id)).map(summary)];
            }
            const equipment = equipmentDelta('instances', before.equipment_instances, after.equipment_instances);
            const installations = equipmentDelta('projects', before.equipment_projects, after.equipment_projects);
            entry.before = {inventory: priorInventory, gold_cp: before.gold_cp, projects: priorProjects, purchases: priorPurchases, equipment_instances: equipment[0], equipment_projects: installations[0]};
            entry.after = {inventory: nextInventory, gold_cp: after.gold_cp, projects: nextProjects, purchases: nextPurchases, equipment_instances: equipment[1], equipment_projects: installations[1]};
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
            if (state.schema_version !== 3) throw Error('This save format is unsupported. Import a supported Crafttable backup.');
            integer(state.revision, 0, 1000000000); integer(state.gold_cp, 0, 100000000000); integer(state.persuasion, -10, 30);
            if (!['all', 'bg3', 'dnd-2024'].includes(state.mode)) throw Error('Unknown rule mode.');
            if (state.rules_view_version !== undefined && state.rules_view_version !== 1) throw Error('Unknown rules view version.');
            quantities(state.inventory, 'Inventory'); purchaseCheck(state.purchases); projectsCheck(state.projects);
            equipmentCheck(state.equipment_instances, state.equipment_projects, false);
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
            if (saved.schema_version === 3) {
                const current=validate(clone(saved));
                if (current.rules_view_version === undefined) {current.mode='all';current.rules_view_version=1;}
                return validate(current);
            }
            if (saved.schema_version !== 1 && saved.schema_version !== 2) throw Error('Unsupported backup version.');
            const next = clone(saved);
            if (saved.schema_version === 1) {
                quantities(saved.inventory, 'Inventory'); purchaseCheck(saved.purchases);
                if (!Array.isArray(saved.projects) || !Array.isArray(saved.requirements)) throw Error('Malformed legacy workshop.');
                Object.assign(next, {mode: 'all', rules_view_version: 1, plans: [], protected_items: [], history: [], transfers: [], basket: []});
                next.requirements = next.requirements.map(value => value === 'Woodcarver’s Tools' && !knownRequirements.has(value) ? 'Smith’s Tools' : value);
                next.requirements = [...new Set(next.requirements)];
                next.projects = next.projects.map(project => {
                    const recipe = recipes.get(project.recipe_id);
                    if (!recipe) throw Error('An old project recipe is unavailable; keep the old backup for migration.');
                    return Object.assign({}, project, projectSnapshot(recipe, project.batches, project.total_hours, [{recipe_id: recipe.id, batches: project.batches}]), {migration_note: 'Legacy project adopted the recipe terms installed during migration; no original output snapshot existed.'});
                });
            }
            // V2 never owned instances. Reject attempts to smuggle v3 ownership
            // through an old backup version rather than silently dropping it.
            if (own(next,'equipment_instances') || own(next,'equipment_projects')) throw Error('Equipment collections require save format 3.');
            next.schema_version = 3; next.equipment_instances = []; next.equipment_projects = [];
            if (!Array.isArray(next.history)) throw Error('Workshop history must be a list.');
            next.history.forEach(entry => {
                for (const key of ['before','after']) {
                    map(entry[key], 'Legacy history snapshot');
                    if (own(entry[key],'equipment_instances') || own(entry[key],'equipment_projects')) throw Error('Legacy history has unsupported equipment fields.');
                    entry[key].equipment_instances = []; entry[key].equipment_projects = [];
                }
            });
            if (next.rules_view_version === undefined) { next.mode = 'all'; next.rules_view_version = 1; }
            return validate(compactHistory(validate(next)));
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
        function equipmentInstance(state, id) {
            const instance = state.equipment_instances.find(row => row.id === id);
            if (!instance) throw Error('Owned armor instance unavailable.'); return instance;
        }
        function individualizeEquipment(state, itemId, label, notes) {
            validate(state); const item = items.get(itemId);
            if (!isArmor(item)) throw Error('Choose a supported tabletop suit of armor, not a shield or BG3 item.');
            const reserved = planAll(state).reserved[itemId] || 0;
            if (state.protected_items.includes(itemId) || (state.inventory[itemId] || 0) - reserved < 1) throw Error('Own one unprotected, unreserved suit before customizing it.');
            textValue(label, 'equipment label', 120); textValue(notes, 'equipment notes', 2000, true);
            const next = clone(state); next.inventory[itemId] -= 1;
            const instance = {id: uid('equipment'), item_id: itemId, label: label.trim(), notes, modifications: []};
            next.equipment_instances.push(instance);
            return finish(state,next,'equipment-personalize','Set aside owned armor · '+instance.label,{instance_id:instance.id,item_id:itemId});
        }
        function setEquipmentDetails(state, instanceId, label, notes) {
            validate(state); textValue(label, 'equipment label', 120); textValue(notes, 'equipment notes', 2000, true);
            const next=clone(state), instance=equipmentInstance(next,instanceId); instance.label=label.trim(); instance.notes=notes;
            return finish(state,next,'equipment-details','Updated owned armor · '+instance.label,{instance_id:instanceId});
        }
        function startModification(state, instanceId, modificationId, options) {
            validate(state); map(options,'Modification approval');
            if (options.dm_approved !== true) throw Error('Confirm DM approval of this homebrew modification.');
            const instance=equipmentInstance(state,instanceId), definition=modifications.get(modificationId);
            if (!definition) throw Error('Modification unavailable in this content pack.');
            const terms=modificationSnapshot(definition); modificationTermsCheck(terms);
            if (!terms.compatible_item_ids.includes(instance.item_id)) throw Error('This modification is not compatible with this armor.');
            if (instance.modifications.some(mod=>mod.definition_id===modificationId)) throw Error('This modification is already installed.');
            if (state.equipment_projects.some(project=>project.instance_id===instanceId && project.status==='active')) throw Error('This armor already has a modification project in progress.');
            const unmet=terms.requirements.filter(value=>!state.requirements.includes(value));
            if (unmet.length) throw Error('Confirm access and proficiency: '+unmet.join(', '));
            const reserved=planAll(state).reserved;
            for (const input of terms.inputs) {
                if (state.protected_items.includes(input.item_id) || (state.inventory[input.item_id]||0)-(reserved[input.item_id]||0)<input.quantity) throw Error('Gather unprotected, unreserved '+items.get(input.item_id).name+' for this installation.');
            }
            const next=clone(state); terms.inputs.forEach(input=>{next.inventory[input.item_id]-=input.quantity;});
            const project={id:uid('equipment-project'),instance_id:instanceId,name:terms.name+' · '+instance.label,status:'active',hours:0,total_hours:terms.duration_hours,terms};
            next.equipment_projects.push(project);
            return finish(state,next,'modification-start','Started '+project.name,{project_id:project.id,instance_id:instanceId,definition_id:modificationId});
        }
        function workModification(state, projectId, hours) {
            validate(state); const next=clone(state), project=next.equipment_projects.find(row=>row.id===projectId);
            if (!project || project.status!=='active') throw Error('This modification project has already finished.');
            integer(hours,1,project.total_hours-project.hours); project.hours+=hours;
            if (project.hours===project.total_hours) {
                const instance=equipmentInstance(next,project.instance_id);
                if (instance.modifications.some(mod=>mod.definition_id===project.terms.definition_id)) throw Error('This modification is already installed.');
                instance.modifications.push(Object.assign(clone(project.terms),{project_id:project.id,installed_at:new Date().toISOString()})); project.status='complete';
            }
            return finish(state,next,project.status==='complete'?'modification-complete':'modification-work',project.name+' · '+hours+' work hours',{project_id:projectId,instance_id:project.instance_id,hours});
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
        return {fresh,validate,migrate,plan,craft,work,stock,price,purchase,savePlan,removePlan,planAll,craftSavedPlan,quoteBasket,checkout,setQuantity,setSettings,setProtected,undo,canUndo,prepareTransfer,receiveTransfer,individualizeEquipment,setEquipmentDetails,startModification,workModification,items,recipes,processes,modifications};
    }
    root.CraftEngine={create};
    if(typeof module!=='undefined') module.exports={create};
})(typeof globalThis!=='undefined'?globalThis:window);
