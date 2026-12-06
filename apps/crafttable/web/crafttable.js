'use strict';
// Keep the offline shell compatible with older, updated Android WebViews.
if (!Element.prototype.replaceChildren) {
    Element.prototype.replaceChildren = function () {
        while (this.firstChild) this.removeChild(this.firstChild);
        for (const node of arguments) this.appendChild(typeof node === 'string' ? document.createTextNode(node) : node);
    };
}
let data, engine, state, details = {}, selectedRecipe = '', selectedBatches = 1, selectedOptions = {}, editingPlan = '', selectedShop = 'all', readyOnly = false, view = 'recipes', noticeTimer, settingsDraft = null, modalReturn = null, inbox = [];
let merchantDirectory = {settings: [], regions: [], settlements: [], merchants: []};
let shopLocation = {setting_id: '', region_id: '', settlement_id: ''};
const byId = id => document.getElementById(id);
const money = cp => (cp / 100).toLocaleString(undefined, {maximumFractionDigits: 2}) + ' gp';
const clone = value => JSON.parse(JSON.stringify(value));
function el(tag, text, className) { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if (className) node.className = className; return node; }
function button(text, action, className) { const node = el('button', text, className); node.onclick = () => safe(action); return node; }
function notice(text) { byId('notice').textContent = text; clearTimeout(noticeTimer); noticeTimer = setTimeout(() => { byId('notice').textContent = ''; }, 7000); }
function safe(action) { try { return action(); } catch (error) { notice(error.message); return undefined; } }
function integer(value, max) { const number = Number(value); if (!Number.isInteger(number) || number < 1 || number > (max || 999)) throw Error('Enter a positive whole number up to ' + (max || 999) + '.'); return number; }
function commit(next) {
    next.revision = state.revision + 1;
    engine.validate(next);
    const error = Workshop.save(JSON.stringify(next), state.revision);
    if (error) throw Error(error);
    state = next;
    refresh();
}
function update(change) { const next = clone(state); change(next); commit(next); }
function today() { return Workshop.today(); }
function modeName(mode) { return mode === 'all' ? 'All' : mode === 'bg3' ? 'BG3' : 'D&D 2024'; }
function matchesRules(item) { return state.mode === 'all' || item.ruleset === state.mode; }
function showView(next) {
    view = next;
    document.querySelectorAll('.view').forEach(section => { section.hidden = section.id !== next; });
    document.querySelectorAll('nav button').forEach(node => node.classList.toggle('active', node.dataset.view === next));
    refresh();
}
function icon(item) { const image = el('img'); image.className = 'item-icon'; image.src = 'images/types/' + item.icon + '.svg'; image.alt = ''; return image; }
function empty(grid, text) { grid.appendChild(el('p', text, 'empty')); }
function source(parent, url, label) {
    if (!url || !/^https:\/\//.test(url)) return;
    const link = el('a', label || 'Read the source', 'source-link'); link.href = url;
    link.onclick = event => { event.preventDefault(); Workshop.openSource(url); }; parent.appendChild(link);
}
function recipeOutput(recipe) { return engine.items.get(recipe.outputs[0].item_id); }
function timeLabel(hours) { return hours ? hours + ' work hours · ' + Math.ceil(hours / 8) + ' eight-hour days' : 'Instant alchemy'; }
function describeMissing(result) { return Object.keys(result.missing).length ? Object.keys(result.missing).length + ' supply types to gather' : result.unmet.length ? 'Confirm tools & proficiency' : result.physical_materials_required ? 'Confirm suitable physical materials' : 'Ready'; }
function ingredientNames(recipe, seen) {
    const visited = new Set(seen || []); if (visited.has(recipe.id)) return [];
    visited.add(recipe.id); const names = [];
    recipe.inputs.forEach(input => {
        const choices = input.item_id ? [engine.items.get(input.item_id)] : data.items.filter(item => item.ruleset === recipe.ruleset && item.tags.includes(input.tag));
        choices.forEach(item => { names.push(item.name); data.recipes.filter(row => row.ruleset === recipe.ruleset && row.outputs.some(output => output.item_id === item.id)).forEach(row => names.push.apply(names, ingredientNames(row, visited))); });
    });
    return names;
}
function renderRecipes() {
    const grid = byId('recipe-grid'); grid.replaceChildren();
    const term = byId('search').value.toLowerCase().trim(), category = byId('category').value, tool = byId('tool-filter').value, maxTime = byId('time-filter').value;
    let count = 0;
    data.recipes.forEach(recipe => {
        if (!matchesRules(recipe) || (category && recipe.category !== category)) return;
        if (term && ![recipe.name, recipeOutput(recipe).summary].concat(ingredientNames(recipe)).join(' ').toLowerCase().includes(term)) return;
        const plan = engine.plan(recipe.id, state);
        if (tool && !plan.requirements.includes(tool)) return;
        if (maxTime !== '' && plan.hours > Number(maxTime)) return;
        if (readyOnly && !plan.ready) return;
        count++;
        const card = button('', () => openRecipe(recipe.id), 'card'); card.setAttribute('data-recipe-id', recipe.id);
        card.append(icon(recipeOutput(recipe)), el('div', recipe.category + ' · ' + modeName(recipe.ruleset), 'label'), el('h3', recipe.name), el('p', recipeOutput(recipe).summary));
        card.appendChild(el('div', (plan.ready ? 'Ready' : describeMissing(plan)) + ' · ' + timeLabel(plan.hours), 'foot'));
        grid.appendChild(card);
    });
    byId('results').textContent = count + ' recipes' + (readyOnly ? ' you can start from unprotected supplies' : ' · tap for ingredients, process and finished-item details');
    if (!count) empty(grid, readyOnly ? 'Nothing ready yet. Add supplies and confirm your tools, or choose “I want to craft…” to plan what to gather.' : 'No matching recipes. Try Clear filters or the other rule mode.');
}
function showModal(title, preserve) {
    const wasOpen = !byId('detail-backdrop').hidden;
    if (!wasOpen) modalReturn = document.activeElement;
    const heading = byId('detail-body').querySelector('h2'); if (heading) heading.id = 'detail-title';
    byId('detail-backdrop').hidden = false; document.body.style.overflow = 'hidden';
    if (!preserve) { byId('detail-backdrop').scrollTop = 0; byId('detail-close').focus(); }
}
function closeDetail() {
    const open = !byId('detail-backdrop').hidden;
    byId('detail-backdrop').hidden = true; document.body.style.overflow = '';
    if (open && modalReturn && document.contains(modalReturn)) modalReturn.focus();
    return open;
}
function itemLink(item) {
    const link = el('a', item.name, 'item-link'); link.href = '#item/' + encodeURIComponent(item.id);
    link.setAttribute('aria-label', 'Inspect ' + item.name); link.dataset.itemId = item.id;
    link.onclick = event => { event.preventDefault(); safe(() => inspectItem(item)); };
    return link;
}
function inspectIngredientFamily(tag, ruleset) {
    const body = byId('detail-body'); body.replaceChildren(el('h2', 'Choose an extract · ' + tag), el('p', '“Any” means one extract from this family. Tap an item to learn what it is.'));
    const list = el('ul', undefined, 'ingredients');
    data.items.filter(item => item.ruleset === ruleset && item.tags.includes(tag)).forEach(item => {
        const row = el('li'); row.append(itemLink(item), el('span', (state.inventory[item.id] || 0) + ' owned')); list.appendChild(row);
    });
    body.appendChild(list);
    if (selectedRecipe) body.appendChild(button('Back to recipe', () => openRecipe(selectedRecipe, selectedBatches, selectedOptions, editingPlan)));
    showModal('Ingredient family');
}
function consumptionList(parent, map, heading) {
    const ids = Object.keys(map || {}).filter(id => map[id] > 0); if (!ids.length) return;
    parent.appendChild(el('h3', heading)); const list = el('ul', undefined, 'ingredients');
    ids.forEach(id => { const row = el('li'); row.append(el('span', map[id] + ' ×'), itemLink(engine.items.get(id))); list.appendChild(row); });
    parent.appendChild(list);
}
function previewRecipe(id, batches, options, planId) {
    if (!planId) return engine.plan(id, state, batches, options);
    const preview = clone(state), index = preview.plans.findIndex(row => row.id === planId);
    if (index >= 0) preview.plans = preview.plans.slice(0, index);
    return engine.plan(id, preview, batches, options);
}
function openRecipe(id, batches, options, planId, preserve) {
    batches = batches || 1;
    const recipe = engine.recipes.get(id); if (!recipe) return notice('This recipe is not in the installed content pack.');
    if (state.mode !== 'all' && recipe.ruleset !== state.mode) commit(engine.setSettings(state, {mode: recipe.ruleset}));
    selectedRecipe = id; selectedBatches = batches; selectedOptions = clone(options || {}); editingPlan = planId || '';
    const scroll = byId('detail-backdrop').scrollTop;
    const result = previewRecipe(id, batches, selectedOptions, editingPlan), body = byId('detail-body'); body.replaceChildren();
    body.append(el('span', modeName(recipe.ruleset) + ' CRAFTING', 'eyebrow'), el('h2', recipe.name), el('p', recipeOutput(recipe).summary));
    const controls = el('div', undefined, 'actions');
    const batchLabel = el('label', 'Batches'), batchInput = el('input'); batchInput.id = 'recipe-batches'; batchInput.type = 'number'; batchInput.min = 1; batchInput.max = 999; batchInput.value = batches;
    batchInput.onchange = () => safe(() => { const next = clone(selectedOptions); next.physical_materials = false; openRecipe(id, integer(batchInput.value), next, editingPlan, true); byId('recipe-batches').focus(); });
    batchLabel.appendChild(batchInput); controls.appendChild(batchLabel);
    const outputText = recipe.outputs.map(output => output.quantity * batches + ' × ' + engine.items.get(output.item_id).name).join(' · ');
    controls.appendChild(el('p', 'Produces ' + outputText, 'output-total')); body.appendChild(controls);
    body.appendChild(el('h3', 'Recipe ingredients · total for ' + batches + ' batch' + (batches === 1 ? '' : 'es')));
    const list = el('ul', undefined, 'ingredients');
    recipe.inputs.forEach(input => {
        const row = el('li'); row.appendChild(el('span', input.quantity * batches + ' ×'));
        if (input.item_id) row.appendChild(itemLink(engine.items.get(input.item_id)));
        else {
            const link = el('a', 'any ' + input.tag, 'item-link'); link.href = '#family/' + encodeURIComponent(input.tag);
            link.onclick = event => { event.preventDefault(); inspectIngredientFamily(input.tag, recipe.ruleset); }; row.appendChild(link);
        }
        list.appendChild(row);
    });
    if (!recipe.inputs.length) list.appendChild(el('li', 'Suitable physical materials are required even when the rounded monetary expense is zero.'));
    body.appendChild(list);
    const wildcardTags = [...new Set(result.operations.reduce((tags, op) => tags.concat(engine.recipes.get(op.recipe_id).inputs.filter(input => input.tag).map(input => input.tag)), []))];
    if (wildcardTags.length) {
        body.appendChild(el('h3', 'Choose interchangeable ingredients'));
        body.appendChild(el('p', 'Three matching raw ingredients make one extract. “Any” means one extract from that family. This plan can prepare extracts automatically from your raw supplies.', 'muted'));
        wildcardTags.forEach(tag => {
            const label = el('label', 'For any ' + tag), select = el('select'); const automatic = el('option', 'Automatic · respect protected stock'); automatic.value = ''; select.appendChild(automatic);
            data.items.filter(item => item.ruleset === recipe.ruleset && item.tags.includes(tag)).forEach(item => { const opt = el('option', item.name + (state.protected_items.includes(item.id) ? ' · protected' : '')); opt.value = item.id; select.appendChild(opt); });
            select.value = (selectedOptions.choices || {})[tag] || '';
            select.onchange = () => safe(() => { const next = clone(selectedOptions); next.choices = next.choices || {}; if (select.value) next.choices[tag] = select.value; else delete next.choices[tag]; openRecipe(id, batches, next, editingPlan, true); });
            label.appendChild(select); body.appendChild(label);
        });
    }
    if (recipe.physical_materials_required || !recipe.inputs.length || result.physical_materials_required) {
        const label = el('label', undefined, 'check'), check = el('input'); check.type = 'checkbox'; check.checked = Boolean(selectedOptions.physical_materials); check.id = 'physical-materials';
        check.onchange = () => safe(() => { const next = clone(selectedOptions); next.physical_materials = check.checked; openRecipe(id, batches, next, editingPlan, true); });
        label.append(check, el('span', 'I have suitable physical materials for all ' + batches + ' batches, with DM approval.')); body.appendChild(label);
    }
    body.appendChild(el('h3', Object.keys(result.missing).length ? 'What you need to find' : 'Your unprotected supplies cover the ingredients'));
    if (Object.keys(result.missing).length) {
        const missing = el('ul', undefined, 'ingredients');
        Object.keys(result.missing).forEach(itemId => { const item = engine.items.get(itemId), row = el('li'); row.append(el('span', result.missing[itemId] + ' ×', 'missing'), itemLink(item), button('Compare shops', () => { selectedShop = 'all'; byId('shop-search').value = item.name; byId('shopping-only').checked = false; closeDetail(); showView('shops'); })); missing.appendChild(row); }); body.appendChild(missing);
    }
    consumptionList(body, result.consumed || result.used, 'Exact supplies this action consumes');
    if (state.protected_items.length) body.appendChild(el('p', 'Protected items are excluded from consumption. Change protection in My supplies if needed.', 'muted'));
    if (result.operations.length > 1) body.appendChild(el('p', 'This plan includes ' + (result.operations.length - 1) + ' preparation steps. Intermediate ingredients are accounted for automatically.', 'rule-note'));
    if (result.requirements.length) body.appendChild(el('p', 'Tools & proficiency — ' + result.requirements.map(value => (result.unmet.includes(value) ? 'Confirm ' : '✓ ') + value).join(' · '), 'rule-note'));
    if (result.unmet.length) body.appendChild(button('Confirm workshop setup', () => { closeDetail(); showView('settings'); }));
    body.append(el('h3', 'The process'), el('p', timeLabel(result.hours), 'muted'));
    result.operations.forEach(op => {
        const sub = engine.recipes.get(op.recipe_id), process = engine.processes.get(sub.process_id);
        body.appendChild(el('h4', sub.name + ' · repeat ' + op.batches + ' time' + (op.batches === 1 ? '' : 's')));
        body.appendChild(el('p', 'The following instructions are per batch. Repeat the entire operation ' + op.batches + ' time' + (op.batches === 1 ? '' : 's') + '.', 'muted'));
        const steps = el('ol', undefined, 'steps'); process.steps.forEach(step => steps.appendChild(el('li', step.text))); body.appendChild(steps);
    });
    if (recipe.ruleset === 'bg3') body.appendChild(el('p', 'BG3 alchemy assumes you know the recipe and craft outside combat. This is the video-game process; using it in tabletop D&D requires your DM’s approval.', 'rule-note'));
    if (recipe.category === 'Enchanting') body.appendChild(el('p', 'This plan tracks one crafter working eight-hour days. Your DM approves suitable magical materials. The published availability check is 75% in a city or 25% in another settlement; after failure, wait seven days before checking that settlement again. Campaign shop stock does not make or replace this check.', 'rule-note'));
    if (recipe.changes) body.appendChild(el('p', recipe.changes, 'rule-note'));
    const actions = el('div', undefined, 'actions');
    const make = button(result.hours ? 'Start crafting project' : 'Craft now', () => {
        if (!confirm('Consume the previewed supplies to make ' + outputText + (result.hours ? ' as a timed project?' : '?'))) return;
        let next = state; if (editingPlan) { next = engine.savePlan(next, id, batches, selectedOptions, editingPlan); next = engine.craftSavedPlan(next, editingPlan); } else next = engine.craft(next, id, batches, selectedOptions); commit(next); closeDetail(); notice(result.hours ? 'Materials committed. Log work in Projects.' : 'Crafted and added to My supplies.'); if (result.hours) showView('projects');
    }, 'primary'); make.id = 'craft-now'; make.disabled = !result.ready;
    actions.append(make, button(editingPlan ? 'Save plan changes' : 'Save crafting plan', () => { commit(engine.savePlan(state, id, batches, selectedOptions, editingPlan || undefined)); closeDetail(); showView('plans'); notice('Plan saved. Its gathering list will update with your supplies.'); }));
    const output = recipeOutput(recipe); if (output.catalog_item_id || details[output.id]) actions.appendChild(button('Inspect finished item', () => inspectItem(output)));
    body.appendChild(actions); source(body, recipe.source_url, 'Recipe & process source');
    showModal(recipe.name, preserve); if (preserve) requestAnimationFrame(() => { byId('detail-backdrop').scrollTop = scroll; });
}
function inspectItem(item) {
    byId('notice').textContent = '';
    const record = details[item.catalog_item_id || item.id], body = byId('detail-body'); body.replaceChildren();
    body.append(el('span', modeName(item.ruleset) + ' · ITEM RULES', 'eyebrow'), el('h2', record ? record.name : item.name));
    if (record) {
        (record.sections || []).forEach(section => { body.append(el('h3', section.title), el('div', section.text, 'rules-text')); });
        (record.source_urls || []).forEach(url => source(body, url, 'Item rules source'));
    } else if (!item.catalog_item_id) { body.append(el('h3', 'About this supply'), el('p', item.summary), el('h3', 'Quantity unit'), el('p', item.unit), el('h3', 'Standard guide price'), el('p', money(engine.price(item.id)) + ' per ' + item.unit + '. The DM decides adjustments.')); } else body.appendChild(el('p', item.summary + ' Full offline rules are not installed for this item. Open the companion guide or source below.', 'rule-note'));
    const actions = el('div', undefined, 'actions');
    if (item.catalog_item_id) actions.appendChild(button('Open in Arms and Equipment', () => { const error = Workshop.inspectItem(item.catalog_item_id); if (error) notice(error); }));
    if (selectedRecipe) actions.appendChild(button('Back to recipe', () => openRecipe(selectedRecipe, selectedBatches, selectedOptions, editingPlan)));
    body.appendChild(actions); source(body, item.source_url, 'Original item source'); showModal(item.name);
}
function planBundle() { return engine.planAll(state); }
function renderPlans() {
    const bundle = planBundle(), grid = byId('plan-grid'); grid.replaceChildren();
    byId('plans-summary').textContent = state.plans.length ? state.plans.length + ' saved goals · ' + timeLabel(bundle.hours) + ' total · ' + Object.keys(bundle.missing).length + ' missing supply types. Priority 1 gets first choice of owned ingredients.' : 'No saved goals yet. Open a recipe and save a crafting plan to build a gathering list.';
    bundle.rows.forEach((row, index) => {
        const recipe = engine.recipes.get(row.recipe_id), card = el('article', undefined, 'card'); card.dataset.planId = row.id;
        card.append(icon(recipeOutput(recipe)), el('div', 'Priority ' + (index + 1) + ' · ' + modeName(recipe.ruleset), 'label'), el('h3', recipe.name), el('p', row.batches + ' batches · ' + describeMissing(row)), el('div', timeLabel(row.hours), 'foot'));
        const actions = el('div', undefined, 'actions');
        actions.append(button('Review plan', () => openRecipe(row.recipe_id, row.batches, row.options, row.id)), button('Start plan', () => { if (!confirm('Start this plan and consume its previewed supplies?')) return; commit(engine.craftSavedPlan(state, row.id)); notice('Plan started. Check Projects or My supplies.'); }, 'primary'));
        actions.lastChild.disabled = !row.ready;
        const earlier = button('Move earlier', () => update(next => { const position = next.plans.findIndex(plan => plan.id === row.id); const moved = next.plans.splice(position, 1)[0]; next.plans.splice(position - 1, 0, moved); })); earlier.disabled = index === 0;
        actions.append(earlier, button('Remove plan', () => commit(engine.removePlan(state, row.id)))); card.appendChild(actions); grid.appendChild(card);
    });
    if (!bundle.rows.length) empty(grid, 'No goals yet. Open a recipe in Workbench and choose Save crafting plan.');
    const gather = byId('gathering-list'); gather.replaceChildren();
    Object.keys(bundle.missing).forEach(id => {
        const item = engine.items.get(id), row = el('div', undefined, 'gather-row');
        row.append(el('span', bundle.missing[id] + ' × ' + item.name + ' · ' + modeName(item.ruleset)), button('Find offers', () => { if (state.mode !== 'all' && item.ruleset !== state.mode) commit(engine.setSettings(state, {mode: item.ruleset})); selectedShop = 'all'; byId('shop-search').value = item.name; byId('shopping-only').checked = true; showView('shops'); })); gather.appendChild(row);
    });
    if (!Object.keys(bundle.missing).length) gather.appendChild(el('p', bundle.rows.length ? 'All planned ingredients are covered. Check tool proficiency and physical material confirmations before starting.' : 'Your combined gathering list appears here once you save a plan.'));
}
function transferItem(item, quantity) {
    if (!Workshop.canSendToArmory()) {
        let hasCompanion=false;try{hasCompanion=!!JSON.parse(Workshop.contentInfo()).companion.manifest;}catch(error){}
        throw Error(hasCompanion ? 'The apps have different libraries. Open Setup, then About & Credits, and use the companion’s library before moving items. Your supplies have not changed.' : 'Install the shared-library Arms and Equipment companion, then match the libraries in About & Credits before moving items. Your supplies have not changed.');
    }
    const count = integer(quantity, 1000000);
    if (!confirm('Move ' + count + ' × ' + item.name + ' from Crafttable to Arms and Equipment? This removes them here. Transfers cannot be undone.')) return;
    const receipt = 'crafttable:' + Date.now() + ':' + state.revision + ':' + Math.random().toString(36).slice(2);
    const transfer = engine.prepareTransfer(state, item.id, count, 'armory', receipt); commit(transfer.state);
    const error = Workshop.sendItem(JSON.stringify(transfer.envelope));
    notice(error ? error + ' Your transfer receipt is in History; you can resend it safely.' : 'Transfer sent. Accept it in Arms and Equipment. The receipt remains in History.');
}
function renderSupplies() {
    const grid = byId('supply-grid'); grid.replaceChildren(); const term = byId('supply-search').value.toLowerCase().trim();
    data.items.filter(item => matchesRules(item) && (!term || item.name.toLowerCase().includes(term)) && (!byId('owned-only').checked || state.inventory[item.id])).forEach(item => {
        const card = el('article', undefined, 'card'); const heading = el('h3'); heading.appendChild(itemLink(item)); card.append(icon(item), el('div', modeName(item.ruleset), 'label'), heading, el('p', item.summary));
        const row = el('div', undefined, 'quantity'), quantity = el('input'); quantity.type = 'number'; quantity.min = 0; quantity.max = 1000000; quantity.value = state.inventory[item.id] || 0; quantity.setAttribute('aria-label', item.name + ' quantity');
        row.append(quantity, button('Set quantity', () => { const value = Number(quantity.value); if (!Number.isInteger(value) || value < 0 || value > 1000000) throw Error('Use a quantity from 0 to 1,000,000.'); commit(engine.setQuantity(state, item.id, value)); notice('Quantity saved and recorded in History.'); }));
        card.append(row, el('div', item.unit, 'muted'));
        const protect = el('label', undefined, 'check'), check = el('input'); check.type = 'checkbox'; check.checked = state.protected_items.includes(item.id); check.onchange = () => safe(() => commit(engine.setProtected(state, item.id, check.checked))); protect.append(check, el('span', 'Protect from crafting')); card.appendChild(protect);
        card.appendChild(button('Find recipes', () => { setDiscovery(false); clearRecipeFilters(); byId('search').value = item.name; showView('recipes'); }));
        if (item.catalog_item_id || details[item.id]) card.appendChild(button('Inspect item', () => inspectItem(item)));
        if (item.catalog_item_id && state.inventory[item.id]) card.appendChild(button('Send quantity to Armory', () => transferItem(item, quantity.value)));
        if ((state.inventory[item.id] || 0) > 0 && armorModifications(item.id).length) {
            const customize = button('Customize one armor', () => openEquipmentForm(item.id));
            const reserved = engine.planAll(state).reserved[item.id] || 0;
            customize.disabled = state.protected_items.includes(item.id) || state.inventory[item.id] <= reserved;
            card.appendChild(customize);
            if (customize.disabled) card.appendChild(el('p', 'Unprotect this armor or release its saved-plan reservation before setting aside an individual piece.', 'muted'));
        }
        grid.appendChild(card);
    });
    if (!grid.children.length) empty(grid, 'No supplies match. Clear the search or turn off Owned only.');
    renderEquipmentInstances(term);
}
function armorModifications(itemId) {
    return (data.modifications || []).filter(definition => (definition.compatible_item_ids || []).includes(itemId));
}
function equipmentInstance(id) {
    const instance = (state.equipment_instances || []).find(row => row.id === id);
    if (!instance) throw Error('This armor piece is no longer in your workshop.');
    return instance;
}
function equipmentProject(instanceId) {
    return (state.equipment_projects || []).find(project => project.instance_id === instanceId && project.status === 'active');
}
function modificationName(row) { return row.name || row.definition_id || row.id || 'Installed modification'; }
function modificationRules(parent, modification) {
    (modification.rules || []).forEach(rule => { parent.append(el('h3', rule.title), el('div', rule.text, 'rules-text')); });
    if (modification.changes) parent.appendChild(el('p', modification.changes, 'rule-note'));
    if (modification.weight_delta_lb !== undefined) parent.appendChild(el('p', 'Added weight: ' + modification.weight_delta_lb + ' lb · Added guide value: ' + money(modification.price_delta_cp || 0) + '. This is a homebrew appraisal; your DM decides adjustments.', 'muted'));
    const sourceUrls = [...new Set([modification.source_url].concat(modification.source_urls || []))];
    sourceUrls.forEach(url => source(parent, url, 'Modification rules source and comparison'));
}
function openEquipmentForm(itemId, instanceId) {
    const item = engine.items.get(itemId), instance = instanceId ? equipmentInstance(instanceId) : null;
    if (!item) throw Error('The base armor is unavailable.');
    const body = byId('detail-body'); body.replaceChildren();
    body.append(el('span', 'YOUR OWNED ARMOR', 'eyebrow'), el('h2', instance ? 'Edit armor name and notes' : 'Customize one armor'));
    body.appendChild(el('p', instance ? 'Keep this armor piece’s identity, enchantments and installed modifications. Editing these notes does not consume another item.' : 'Move one owned ' + item.name + ' out of its interchangeable quantity into an individual armor piece. Your total ownership stays the same; protected or reserved armor cannot be selected.'));
    const nameLabel = el('label', 'Armor name'), name = el('input'); name.id = 'equipment-label'; name.type = 'text'; name.maxLength = 120; name.value = instance ? instance.label : item.name; nameLabel.appendChild(name);
    const notesLabel = el('label', 'Your notes'), notes = el('textarea'); notes.id = 'equipment-notes'; notes.maxLength = 2000; notes.rows = 4; notes.value = instance ? instance.notes : ''; notesLabel.appendChild(notes);
    body.append(nameLabel, notesLabel);
    const save = button(instance ? 'Save armor details' : 'Keep one as individual armor', () => {
        const label = name.value.trim(); if (!label) throw Error('Give this armor piece a name.');
        if (!instance && !confirm('Set aside one ' + item.name + ' as “' + label + '”? Its interchangeable quantity decreases by one; the armor is still yours.')) return;
        commit(instance ? engine.setEquipmentDetails(state, instance.id, label, notes.value) : engine.individualizeEquipment(state, item.id, label, notes.value));
        closeDetail(); showView('supplies'); notice(instance ? 'Armor name and notes saved.' : 'Your armor is now listed under Your individual armor.');
    }, 'primary'); save.id = 'save-equipment-details'; body.appendChild(save);
    showModal(instance ? 'Edit armor details' : 'Customize one armor');
}
function renderEquipmentInstances(term) {
    const grid = byId('equipment-grid'); grid.replaceChildren(); let total = 0;
    (state.equipment_instances || []).forEach(instance => {
        const item = engine.items.get(instance.item_id); if (!item || !matchesRules(item)) return;
        if (term && ![instance.label, instance.notes, item.name].join(' ').toLowerCase().includes(term)) return;
        total++; const card = el('article', undefined, 'card equipment-card'); card.dataset.equipmentId = instance.id;
        const heading = el('h3'), link = el('a', instance.label, 'item-link'); link.href = '#equipment/' + encodeURIComponent(instance.id); link.onclick = event => { event.preventDefault(); safe(() => inspectEquipment(instance.id)); }; heading.appendChild(link);
        card.append(icon(item), el('div', 'ONE OWNED ARMOR PIECE · ' + modeName(item.ruleset), 'label'), heading, el('p', 'Base armor: ' + item.name, 'muted'));
        if (instance.notes) card.appendChild(el('p', instance.notes, 'equipment-notes'));
        const installed = instance.modifications || [], pending = equipmentProject(instance.id);
        if (installed.length) installed.forEach(mod => card.appendChild(el('p', 'Installed · ' + modificationName(mod), 'rule-note')));
        else card.appendChild(el('p', 'No modifications installed.', 'muted'));
        if (installed.length) card.appendChild(el('p', 'Added weight: ' + installed.reduce((sum, mod) => sum + (mod.weight_delta_lb || 0), 0) + ' lb · Combined guide value: ' + money(engine.price(item.id) + installed.reduce((sum, mod) => sum + (mod.price_delta_cp || 0), 0)), 'muted'));
        if (pending) card.appendChild(el('p', 'In the workshop · ' + pending.name + ' · ' + pending.hours + ' / ' + pending.total_hours + ' hours. This piece is reserved until the work is complete.', 'rule-note'));
        const actions = el('div', undefined, 'actions'); actions.append(button('Inspect armor', () => inspectEquipment(instance.id)), button('Edit name & notes', () => openEquipmentForm(item.id, instance.id)));
        armorModifications(item.id).forEach(definition => {
            if (installed.some(mod => (mod.definition_id || mod.id) === definition.id)) return;
            const add = button('Add ' + definition.name.toLowerCase(), () => openModification(instance.id, definition.id), 'primary'); add.disabled = Boolean(pending); add.dataset.modificationId = definition.id; actions.appendChild(add);
        });
        card.append(actions, el('p', 'Individual armor is kept separate from recipe ingredients and Armory transfers. Its base enchantments and personal notes stay with this piece.', 'muted')); grid.appendChild(card);
    });
    if (!total) empty(grid, (state.equipment_instances || []).length ? 'No individual armor matches the current rules and search filters.' : 'No individual armor yet. Record an owned armor quantity below, then choose Customize one armor.');
}
function inspectEquipment(instanceId) {
    const instance = equipmentInstance(instanceId), item = engine.items.get(instance.item_id), record = details[item.catalog_item_id || item.id];
    const body = byId('detail-body'); body.replaceChildren(); body.append(el('span', 'YOUR OWNED ARMOR · ' + modeName(item.ruleset), 'eyebrow'), el('h2', instance.label), el('p', 'Base armor: ' + item.name, 'rule-note'));
    if (instance.notes) body.append(el('h3', 'Your notes'), el('p', instance.notes, 'equipment-notes'));
    if (record) { (record.sections || []).forEach(section => body.append(el('h3', section.title), el('div', section.text, 'rules-text'))); (record.source_urls || []).forEach(url => source(body, url, 'Base armor rules source')); }
    else body.appendChild(el('p', item.summary));
    (instance.modifications || []).forEach(mod => { body.appendChild(el('h2', modificationName(mod))); modificationRules(body, mod); });
    if ((instance.modifications || []).length) body.appendChild(el('p', 'Combined guide appraisal: ' + money(engine.price(item.id) + instance.modifications.reduce((sum, mod) => sum + (mod.price_delta_cp || 0), 0)) + '. Added modification weight: ' + instance.modifications.reduce((sum, mod) => sum + (mod.weight_delta_lb || 0), 0) + ' lb. The DM decides price adjustments.', 'rule-note'));
    const pending = equipmentProject(instanceId);
    if (pending) body.appendChild(el('p', pending.name + ' is in progress: ' + pending.hours + ' / ' + pending.total_hours + ' hours. Modification benefits begin only when installation is complete.', 'rule-note'));
    body.appendChild(el('p', 'Base armor and enchantment rules remain as printed above. Modification effects apply only as stated; an armor AC bonus does not become a weapon attack bonus.', 'rule-note'));
    body.appendChild(button('Edit name & notes', () => openEquipmentForm(item.id, instance.id))); showModal(instance.label);
}
function openModification(instanceId, modificationId, approved) {
    const instance = equipmentInstance(instanceId), definition = engine.modifications.get(modificationId);
    if (!definition) throw Error('This modification is not in the installed content pack.');
    const body = byId('detail-body'); body.replaceChildren();
    body.append(el('span', 'ARMOR MODIFICATION · HOMEBREW', 'eyebrow'), el('h2', 'Add ' + definition.name.toLowerCase()), el('p', 'Modify “' + instance.label + '” · ' + engine.items.get(instance.item_id).name, 'rule-note'), el('p', 'This installation preserves the same armor piece, its existing enchantments and your notes. It does not create another suit.'));
    body.append(el('h3', 'Materials and work'), el('p', timeLabel(definition.duration_hours)));
    const reservations = engine.planAll(state).reserved, shortages = [], list = el('ul', undefined, 'ingredients');
    (definition.inputs || []).forEach(input => {
        const item = engine.items.get(input.item_id), available = state.protected_items.includes(item.id) ? 0 : Math.max(0, (state.inventory[item.id] || 0) - (reservations[item.id] || 0));
        const link = itemLink(item);
        link.onclick = event => { event.preventDefault(); safe(() => { inspectItem(item); byId('detail-body').appendChild(button('Back to armor installation', () => openModification(instance.id, definition.id, approval.checked))); }); };
        const row = el('li'); row.append(el('span', input.quantity + ' ×'), link, el('span', available + ' unreserved available', 'muted'));
        if (state.protected_items.includes(item.id)) row.appendChild(el('span', 'Protected in My supplies', 'muted'));
        else if (reservations[item.id]) row.appendChild(el('span', reservations[item.id] + ' reserved by saved plans', 'muted'));
        list.appendChild(row);
        if (available < input.quantity) shortages.push({item, quantity: input.quantity - available});
    });
    body.appendChild(list);
    const unmet = definition.requirements.filter(value => !state.requirements.includes(value));
    body.appendChild(el('p', 'Tools & proficiency — ' + definition.requirements.map(value => (unmet.includes(value) ? 'Confirm ' : '✓ ') + value).join(' · '), 'rule-note'));
    if (shortages.length) {
        body.appendChild(el('h3', 'Gather before installation'));
        shortages.forEach(row => body.appendChild(el('p', row.quantity + ' more × ' + row.item.name)));
        body.appendChild(button('Review owned materials', () => { byId('supply-search').value = shortages[0].item.name; byId('owned-only').checked = true; closeDetail(); showView('supplies'); }));
        body.appendChild(button('Find installation materials', () => { selectedShop = 'all'; byId('shop-search').value = shortages[0].item.name; byId('shopping-only').checked = false; closeDetail(); showView('shops'); }));
    }
    if (unmet.length) body.appendChild(button('Confirm workshop setup', () => { closeDetail(); showView('settings'); }));
    modificationRules(body, definition);
    body.appendChild(el('h3', 'Installation process')); const steps = el('ol', undefined, 'steps'); (definition.steps || []).forEach(step => steps.appendChild(el('li', step.text))); body.appendChild(steps);
    const label = el('label', undefined, 'check'), approval = el('input'); approval.id = 'modification-dm-approved'; approval.type = 'checkbox'; approval.checked = Boolean(approved); label.append(approval, el('span', 'My DM approves this homebrew modification and its installation on this armor.')); body.appendChild(label);
    const start = button('Start armor modification', () => {
        if (!approval.checked) throw Error('Confirm your DM’s approval before installing this homebrew modification.');
        if (!confirm('Start ' + definition.name + ' on “' + instance.label + '”? The listed materials are consumed now and this armor is reserved for ' + definition.duration_hours + ' work hours.')) return;
        commit(engine.startModification(state, instance.id, definition.id, {dm_approved: true})); closeDetail(); showView('projects'); notice('Installation started. Log work hours to finish this same armor piece.');
    }, 'primary'); start.id = 'start-armor-modification';
    const installed = (instance.modifications || []).some(mod => (mod.definition_id || mod.id) === definition.id), pending = equipmentProject(instance.id);
    function updateStart() { start.disabled = Boolean(shortages.length || unmet.length || pending || installed || !approval.checked); }
    approval.onchange = updateStart; updateStart(); body.appendChild(start);
    if (pending || installed) body.appendChild(el('p', installed ? 'This modification is already installed on this armor.' : 'This armor already has installation work in progress.', 'rule-note'));
    body.appendChild(button('Back to this armor', () => inspectEquipment(instanceId))); showModal('Add ' + definition.name);
}
function renderEquipmentProjects(grid) {
    (state.equipment_projects || []).slice().reverse().forEach(project => {
        const instance = equipmentInstance(project.instance_id), item = engine.items.get(instance.item_id), card = el('article', undefined, 'card equipment-project'); card.dataset.equipmentProjectId = project.id;
        card.append(icon(item), el('div', 'ARMOR INSTALLATION', 'label'), el('h3', project.name), el('p', instance.label + ' · ' + item.name), el('p', project.hours + ' / ' + project.total_hours + ' hours · ' + project.status));
        const progress = el('div', undefined, 'progress'), fill = el('span'); fill.style.width = 100 * project.hours / project.total_hours + '%'; progress.appendChild(fill); card.appendChild(progress);
        if (project.status === 'active') {
            const row = el('div', undefined, 'work-hours'), hours = el('input'); hours.type = 'number'; hours.min = 1; hours.max = project.total_hours - project.hours; hours.value = Math.min(8, project.total_hours - project.hours); hours.setAttribute('aria-label', 'Armor installation hours worked');
            row.append(hours, button('Log installation hours', () => { commit(engine.workModification(state, project.id, integer(hours.value, project.total_hours - project.hours))); notice('Installation work recorded.'); })); card.appendChild(row);
        } else card.appendChild(el('p', 'Complete · modification installed on the original armor piece.', 'rule-note'));
        card.append(button('Read agreed installation', () => openEquipmentProject(project.id)), button('Inspect this armor', () => inspectEquipment(instance.id))); grid.appendChild(card);
    });
}
function openEquipmentProject(projectId) {
    const project = (state.equipment_projects || []).find(row => row.id === projectId); if (!project) throw Error('This installation project is unavailable.');
    const instance = equipmentInstance(project.instance_id), terms = project.terms, body = byId('detail-body'); body.replaceChildren();
    body.append(el('span', 'AGREED ARMOR INSTALLATION', 'eyebrow'), el('h2', project.name), el('p', instance.label + ' · ' + project.hours + ' / ' + project.total_hours + ' hours · ' + project.status));
    if (terms) {
        body.appendChild(el('p', 'Modification version ' + (terms.definition_version || terms.version) + ' · the agreed terms remain with this project.', 'muted'));
        modificationRules(body, terms);
        const steps = el('ol', undefined, 'steps'); (terms.steps || []).forEach(step => steps.appendChild(el('li', step.text))); body.append(el('h3', 'Agreed process'), steps);
    }
    body.appendChild(button('Inspect this armor', () => inspectEquipment(instance.id))); showModal(project.name);
}
function renderProjects() {
    const grid = byId('project-grid'); grid.replaceChildren();
    state.projects.slice().reverse().forEach(project => {
        const recipe = engine.recipes.get(project.recipe_id), output = engine.items.get(project.outputs[0].item_id), card = el('article', undefined, 'card');
        card.append(icon(output), el('h3', project.name), el('p', project.batches + ' batches · ' + project.hours + ' / ' + project.total_hours + ' hours'));
        const progress = el('div', undefined, 'progress'), fill = el('span'); fill.style.width = 100 * project.hours / project.total_hours + '%'; progress.appendChild(fill); card.append(progress);
        if (project.status === 'active') {
            const row = el('div', undefined, 'work-hours'), hours = el('input'); hours.type = 'number'; hours.min = 1; hours.max = project.total_hours - project.hours; hours.value = Math.min(8, project.total_hours - project.hours); hours.setAttribute('aria-label', 'Hours worked');
            row.append(hours, button('Log hours', () => { commit(engine.work(state, project.id, integer(hours.value, project.total_hours - project.hours))); notice('Work recorded.'); })); card.appendChild(row);
        } else card.appendChild(el('div', 'Complete · output added to supplies', 'foot'));
        if (project.recipe_version) card.appendChild(el('div', 'Started with recipe version ' + project.recipe_version + ' · agreed outputs preserved', 'muted'));
        card.appendChild(button('Read agreed process', () => openProject(project))); card.appendChild(button('Inspect output', () => inspectItem(output))); grid.appendChild(card);
    });
    renderEquipmentProjects(grid);
    if (!grid.children.length) empty(grid, 'No projects yet. Start a recipe or an armor upgrade, then record in-game work hours here.');
}
function openProject(project) {
    const body = byId('detail-body'); body.replaceChildren();
    body.append(el('span', 'AGREED PROJECT TERMS · ' + modeName(project.ruleset), 'eyebrow'), el('h2', project.name), el('p', 'Recipe version ' + project.recipe_version + ' · content ' + project.content_version, 'muted'));
    body.appendChild(el('p', project.hours + ' / ' + project.total_hours + ' work hours · ' + project.status, 'rule-note'));
    body.appendChild(el('h3', 'Agreed output'));
    project.outputs.forEach(output => body.appendChild(el('p', output.quantity + ' × ' + engine.items.get(output.item_id).name)));
    project.steps.forEach(operation => {
        body.appendChild(el('h3', operation.recipe_name + ' · repeat ' + operation.batches + ' times'));
        body.appendChild(el('p', 'Instructions below are per batch.', 'muted'));
        const steps = el('ol', undefined, 'steps'); operation.steps.forEach(step => steps.appendChild(el('li', step.text))); body.appendChild(steps);
    });
    if (project.migration_note) body.appendChild(el('p', project.migration_note, 'rule-note'));
    showModal(project.name);
}
function neededSupplies() {
    if (state.plans.length) return planBundle().missing;
    return selectedRecipe ? engine.plan(selectedRecipe, state, selectedBatches, selectedOptions).missing : {};
}
function directoryName(collection, id) {
    const row = merchantDirectory[collection].find(value => value.id === id); return row ? row.name : '';
}
function merchantLocations(shopId) {
    return merchantDirectory.merchants.filter(row => row.crafttable_shop_id === shopId);
}
function matchesShopLocation(shopId) {
    if (!shopLocation.setting_id && !shopLocation.region_id && !shopLocation.settlement_id) return true;
    return merchantLocations(shopId).some(row => (!shopLocation.setting_id || row.setting_id === shopLocation.setting_id) &&
        (!shopLocation.region_id || row.region_id === shopLocation.region_id) && (!shopLocation.settlement_id || row.settlement_id === shopLocation.settlement_id));
}
function shopsInLocation() { return data.shops.filter(shop => matchesShopLocation(shop.id)); }
function shopPlace(shopId) {
    const records = merchantLocations(shopId);
    const row = records.find(value => (!shopLocation.setting_id || value.setting_id === shopLocation.setting_id) &&
        (!shopLocation.region_id || value.region_id === shopLocation.region_id) && (!shopLocation.settlement_id || value.settlement_id === shopLocation.settlement_id)) || records[0];
    if (!row) { const shop = data.shops.find(value => value.id === shopId); return shop ? shop.region : 'Location not indexed'; }
    return [directoryName('settlements', row.settlement_id), directoryName('regions', row.region_id), directoryName('settings', row.setting_id)].filter(Boolean).join(' · ');
}
function locationOptions(id, rows, first) {
    const select = byId(id); select.replaceChildren(); const all = el('option', first); all.value = ''; select.appendChild(all);
    rows.slice().sort((a, b) => a.name.localeCompare(b.name)).forEach(row => { const option = el('option', row.name); option.value = row.id; select.appendChild(option); });
}
function normalizedShopLocation(value) {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return null;
    const result = {setting_id: value.setting_id === undefined ? '' : value.setting_id, region_id: value.region_id === undefined ? '' : value.region_id, settlement_id: value.settlement_id === undefined ? '' : value.settlement_id};
    if (Object.keys(result).some(key => typeof result[key] !== 'string')) return null;
    if (result.setting_id && !merchantDirectory.settings.some(row => row.id === result.setting_id)) return null;
    if (result.region_id && (!result.setting_id || !merchantDirectory.regions.some(row => row.id === result.region_id && row.setting_id === result.setting_id))) return null;
    if (result.settlement_id && (!result.region_id || !merchantDirectory.settlements.some(row => row.id === result.settlement_id && row.region_id === result.region_id))) return null;
    return result;
}
function renderShopLocation() {
    locationOptions('shop-setting', merchantDirectory.settings, 'All settings'); byId('shop-setting').value = shopLocation.setting_id;
    const regions = merchantDirectory.regions.filter(row => row.setting_id === shopLocation.setting_id);
    locationOptions('shop-region', regions, 'All regions'); byId('shop-region').value = shopLocation.region_id; byId('shop-region').disabled = !shopLocation.setting_id || !regions.length;
    const towns = merchantDirectory.settlements.filter(row => row.region_id === shopLocation.region_id);
    locationOptions('shop-town', towns, 'All towns and regional shops'); byId('shop-town').value = shopLocation.settlement_id; byId('shop-town').disabled = !shopLocation.region_id || !towns.length;
    const names = [directoryName('settlements', shopLocation.settlement_id), directoryName('regions', shopLocation.region_id), directoryName('settings', shopLocation.setting_id)].filter(Boolean);
    byId('shop-location-context').textContent = names.length ? 'Shopping area: ' + names.join(' · ') + '. ' + shopsInLocation().length + ' indexed shops. Rules mode still applies.' : 'Shopping area: All locations. Compare merchants across settings, or choose where your character is shopping.';
}
function changeShopLocation(value) {
    const checked = normalizedShopLocation(value); if (!checked) throw Error('That shopping location is not in the installed directory.');
    shopLocation = checked; selectedShop = 'all'; byId('shop-search').value = '';
    byId('shop-location-status').textContent = ''; renderShops();
}
function clearShopLocation() { changeShopLocation({setting_id: '', region_id: '', settlement_id: ''}); }
function basketOutsideLocation() { return state.basket.some(line => !matchesShopLocation(line.shop_id)); }
function requireBasketLocation() {
    if (basketOutsideLocation()) throw Error('Your basket includes merchants outside the selected area. Choose All locations, return to their area, or remove those lines before purchasing.');
}
function offersFor(itemId) {
    const item = engine.items.get(itemId);
    if (!item || !matchesRules(item)) return [];
    const date = today(), result = [];
    shopsInLocation().forEach(shop => engine.stock(shop.id, date).filter(stock => stock.item_id === itemId).forEach(stock => {
        const remaining = stock.quantity - (state.purchases[date + '|' + shop.id + '|' + itemId] || 0);
        if (remaining > 0) result.push({shop, stock, remaining, price: engine.price(itemId, state.persuasion, shop.id)});
    }));
    return result.sort((a, b) => a.price - b.price || b.remaining - a.remaining || a.shop.name.localeCompare(b.shop.name));
}
function addBasket(shopId, itemId, quantity) {
    if (!matchesShopLocation(shopId)) throw Error('Choose this merchant’s shopping area before adding its stock.');
    const item = engine.items.get(itemId);
    if (!item || !matchesRules(item)) throw Error('Switch to this item’s rules mode before adding it to your basket.');
    const count = integer(quantity, 1000000);
    update(next => {
        const existing = next.basket.find(line => line.shop_id === shopId && line.item_id === itemId);
        if (existing) existing.quantity += count; else next.basket.push({shop_id: shopId, item_id: itemId, quantity: count});
        engine.quoteBasket(next, next.basket, today());
    }); notice('Added to your saved basket. Review the total before checkout.');
}
function fillBasket() {
    const missing = neededSupplies(), lines = [], unfilled = [];
    Object.keys(missing).forEach(id => {
        let remaining = missing[id]; offersFor(id).forEach(offer => { const quantity = Math.min(remaining, offer.remaining); if (quantity) lines.push({shop_id: offer.shop.id, item_id: id, quantity}); remaining -= quantity; });
        if (remaining) unfilled.push(remaining + ' × ' + engine.items.get(id).name);
    });
    if (!lines.length) { notice('No offers in this shopping area match the gathering list. Your existing basket has been kept.'); return; }
    if (state.basket.length && !confirm('Replace your existing basket with offers available in this shopping area for the current gathering list? Cancel keeps your selections.')) return;
    update(next => { next.basket = lines; });
    notice(lines.length ? 'Basket prepared from current shortages in this shopping area.' + (unfilled.length ? ' Unavailable: ' + unfilled.join(', ') : ' Review prices before checkout.') : 'No available offers match the gathering list.');
}
function renderBasket() {
    const root = byId('basket'); root.replaceChildren(el('h3', 'Your purchase basket'));
    if (!state.basket.length) { root.appendChild(el('p', 'Add supplies from any shop. Your basket is saved until you check out or clear it.', 'muted')); return; }
    let quote, error; try { quote = engine.quoteBasket(state, state.basket, today()); } catch (problem) { error = problem.message; }
    state.basket.forEach((line, index) => {
        const item = engine.items.get(line.item_id), shop = data.shops.find(row => row.id === line.shop_id), row = el('div', undefined, 'basket-row');
        const label = el('span', item.name + ' · ' + shop.name + ' · ' + shopPlace(shop.id) + ' · ' + modeName(item.ruleset));
        const qty = el('input'); qty.type = 'number'; qty.min = 1; qty.max = 1000000; qty.value = line.quantity; qty.setAttribute('aria-label', 'Basket quantity for ' + item.name);
        qty.onchange = () => safe(() => { const value = integer(qty.value, 1000000); update(next => { next.basket[index].quantity = value; }); });
        row.append(label, qty, el('span', money(engine.price(item.id, state.persuasion, line.shop_id) * line.quantity)), button('Remove', () => update(next => { next.basket.splice(index, 1); }))); root.appendChild(row);
    });
    root.appendChild(el('p', quote ? 'Total ' + money(quote.total_cp) + ' · purse ' + money(state.gold_cp) : error, quote && quote.affordable ? 'basket-total' : 'missing'));
    if (quote && !quote.affordable) root.appendChild(el('p', 'You need ' + money(quote.total_cp - state.gold_cp) + ' more. No purchase has been made.', 'missing'));
    const outside = basketOutsideLocation();
    if (outside) root.appendChild(el('p', 'Some basket merchants are outside the selected shopping area. Your selections are preserved. Choose All locations, return to their area, or remove those lines to check out.', 'missing'));
    const actions = el('div', undefined, 'actions'), checkout = button('Confirm purchase', () => {
        requireBasketLocation();
        const current = engine.quoteBasket(state, state.basket, today());
        if (!confirm('Buy all ' + current.lines.length + ' basket lines for ' + money(current.total_cp) + '?')) return;
        requireBasketLocation();
        commit(engine.checkout(state, state.basket, today())); notice('Purchased together. Supplies and gathering list updated.');
    }, 'primary'); checkout.id = 'checkout'; checkout.disabled = !quote || !quote.ready || outside;
    actions.append(checkout, button('Clear basket', () => update(next => { next.basket = []; }))); root.appendChild(actions);
}
function renderShops() {
    renderShopLocation();
    const localShops = shopsInLocation();
    if (selectedShop !== 'all' && !localShops.some(shop => shop.id === selectedShop)) selectedShop = 'all';
    const tabs = byId('shop-tabs'); tabs.replaceChildren();
    const all = button('Compare all shops', () => { selectedShop = 'all'; renderShops(); }); all.classList.toggle('active', selectedShop === 'all'); tabs.appendChild(all);
    localShops.forEach(shop => { const node = button(shop.name, () => { selectedShop = shop.id; renderShops(); }); node.classList.toggle('active', shop.id === selectedShop); tabs.appendChild(node); });
    const date = today(); byId('shop-date').textContent = date;
    const shop = data.shops.find(row => row.id === selectedShop);
    byId('shop-summary').replaceChildren(el('h3', shop ? shop.name + ' · ' + shopPlace(shop.id) : 'Compare today’s merchant offers in this area'), el('p', shop ? shop.description : 'These are campaign-designed shops with estimated inventories and prices. Offers below match the selected location and rules mode.', 'muted'));
    renderBasket();
    const grid = byId('shop-grid'); grid.replaceChildren(); const term = byId('shop-search').value.toLowerCase().trim(), missing = neededSupplies();
    const shops = shop ? [shop] : localShops;
    const offers = [];
    shops.forEach(store => engine.stock(store.id, date).forEach(stock => offers.push({store, stock})));
    offers.sort((a, b) => engine.items.get(a.stock.item_id).name.localeCompare(engine.items.get(b.stock.item_id).name) || a.store.name.localeCompare(b.store.name));
    offers.forEach(offer => {
        const stock = offer.stock, store = offer.store, item = engine.items.get(stock.item_id);
        if (!matchesRules(item) || (term && ![item.name, store.name, shopPlace(store.id)].join(' ').toLowerCase().includes(term)) || (byId('shopping-only').checked && !missing[item.id])) return;
        const remaining = stock.quantity - (state.purchases[date + '|' + store.id + '|' + item.id] || 0), price = engine.price(item.id, state.persuasion, store.id);
        const queued = state.basket.filter(line => line.shop_id === store.id && line.item_id === item.id).reduce((sum, line) => sum + line.quantity, 0);
        const card = el('article', undefined, 'card'); card.append(icon(item), el('div', store.name + ' · ' + shopPlace(store.id) + ' · ' + modeName(item.ruleset), 'label'), el('h3', item.name), el('p', item.summary), el('div', money(price) + ' / ' + item.unit + ' · ' + remaining + ' left' + (queued ? ' · ' + queued + ' in basket' : ''), 'foot'));
        const row = el('div', undefined, 'quantity'), qty = el('input'); qty.type = 'number'; qty.min = 1; qty.max = Math.max(1, remaining - queued); qty.value = Math.max(1, Math.min(missing[item.id] || 1, remaining - queued)); qty.setAttribute('aria-label', item.name + ' purchase quantity at ' + store.name);
        const add = button('Add to basket', () => addBasket(store.id, item.id, qty.value)); add.disabled = remaining <= queued; row.append(qty, add); card.appendChild(row); grid.appendChild(card);
    });
    if (!grid.children.length) empty(grid, 'No matching offers in this area and rule mode. Try All locations, another rules mode or merchant, or clear the search and gathering-list filter.');
}
function economicChanges(before, after) {
    const changes = [], ids = new Set(Object.keys(before.inventory || {}).concat(Object.keys(after.inventory || {})));
    ids.forEach(id => { const old = before.inventory[id] || 0, next = after.inventory[id] || 0; if (old !== next) changes.push(engine.items.get(id).name + ': ' + old + ' → ' + next + ' (' + (next > old ? '+' : '') + (next - old) + ')'); });
    if (before.gold_cp !== after.gold_cp) changes.push('Purse: ' + money(before.gold_cp) + ' → ' + money(after.gold_cp));
    const beforeProjects = before.projects || [], afterProjects = after.projects || [];
    beforeProjects.filter(project => !afterProjects.some(row => row.id === project.id)).forEach(project => changes.push('Project ' + project.name + ': removed by correction'));
    afterProjects.forEach(project => { const prior = beforeProjects.find(row => row.id === project.id); if (!prior || prior.hours !== project.hours || prior.status !== project.status) changes.push('Project ' + project.name + ': ' + (prior ? prior.hours : 0) + ' → ' + project.hours + ' / ' + project.total_hours + ' hours · ' + project.status); });
    const oldArmor = before.equipment_instances || [], newArmor = after.equipment_instances || [];
    oldArmor.filter(row => !newArmor.some(value => value.id === row.id)).forEach(row => changes.push('Individual armor: ' + row.label + ' removed by correction'));
    newArmor.forEach(row => {
        const prior = oldArmor.find(value => value.id === row.id);
        if (!prior) changes.push('Individual armor: ' + row.label + ' set aside from its interchangeable quantity');
        else if (prior.label !== row.label || prior.notes !== row.notes) changes.push('Armor name or notes updated: ' + row.label);
        if (prior && JSON.stringify(prior.modifications) !== JSON.stringify(row.modifications)) changes.push('Armor upgrades · ' + row.label + ': ' + (row.modifications || []).map(modificationName).join(', '));
    });
    const oldWork = before.equipment_projects || [], newWork = after.equipment_projects || [];
    newWork.forEach(row => { const prior = oldWork.find(value => value.id === row.id); if (!prior || prior.hours !== row.hours || prior.status !== row.status) changes.push('Armor installation · ' + row.name + ': ' + (prior ? prior.hours : 0) + ' → ' + row.hours + ' / ' + row.total_hours + ' hours · ' + row.status); });
    return changes;
}
function renderHistory() {
    const grid = byId('history-grid'); grid.replaceChildren();
    state.history.slice().reverse().forEach(entry => {
        const card = el('article', undefined, 'panel history-entry'); card.append(el('div', entry.kind + (entry.date ? ' · ' + new Date(entry.date).toLocaleString() + ' (device time)' : ''), 'label'), el('h3', entry.label || entry.kind));
        const list = el('ul', undefined, 'ledger-changes'); economicChanges(entry.before, entry.after).forEach(text => list.appendChild(el('li', text))); if (!list.children.length) list.appendChild(el('li', 'No inventory or purse change.')); card.appendChild(list);
        const canUndo = engine.canUndo(state, entry.id);
        if (canUndo) card.appendChild(button('Correct this transaction', () => { if (!confirm('Reverse this transaction and restore its prior inventory, individual armor, armor installations, purse, projects and shop purchases?')) return; commit(engine.undo(state, entry.id)); notice('Correction recorded.'); }));
        grid.appendChild(card);
    });
    if (!grid.children.length) empty(grid, 'No transactions yet. Purchases, crafting and manual bookkeeping will appear here.');
    const outbox = byId('transfer-outbox'); outbox.replaceChildren(el('h3', 'Transfer receipts'));
    const transfers = state.transfers.map(row => row.envelope || row).filter(row => row.source === 'crafttable' && row.destination === 'armory');
    outbox.hidden = !transfers.length;
    transfers.forEach(envelope => {
        const item = data.items.find(row => row.catalog_item_id === envelope.catalog_item_id), row = el('div', undefined, 'gather-row');
        row.append(el('span', envelope.quantity + ' × ' + (item ? item.name : envelope.catalog_item_id) + ' · ' + envelope.id), button('Resend receipt', () => { const error = Workshop.sendItem(JSON.stringify(envelope)); if (error) throw Error(error); notice('Receipt resent. The companion rejects duplicate acceptance.'); })); outbox.appendChild(row);
    });
}
function sameRequirements(left, right) { return left.slice().sort().join('\n') === right.slice().sort().join('\n'); }
function rebaseSettingsDraft() {
    if (!settingsDraft) settingsDraft = {
        gold: String(state.gold_cp / 100), persuasion: String(state.persuasion), requirements: state.requirements.slice(),
        base: {gold_cp: state.gold_cp, persuasion: state.persuasion, requirements: state.requirements.slice()},
        dirty: {gold: false, persuasion: false, requirements: false}
    };
    // Keep an actual edit, but refresh untouched fields after purchases and other changes.
    if (!settingsDraft.dirty.gold) { settingsDraft.gold = String(state.gold_cp / 100); settingsDraft.base.gold_cp = state.gold_cp; }
    if (!settingsDraft.dirty.persuasion) { settingsDraft.persuasion = String(state.persuasion); settingsDraft.base.persuasion = state.persuasion; }
    if (!settingsDraft.dirty.requirements) { settingsDraft.requirements = state.requirements.slice(); settingsDraft.base.requirements = state.requirements.slice(); }
}
function settingsConflicts() {
    const conflicts = [];
    if (settingsDraft.dirty.gold && state.gold_cp !== settingsDraft.base.gold_cp) conflicts.push('purse');
    if (settingsDraft.dirty.persuasion && state.persuasion !== settingsDraft.base.persuasion) conflicts.push('Persuasion bonus');
    if (settingsDraft.dirty.requirements && !sameRequirements(state.requirements, settingsDraft.base.requirements)) conflicts.push('tools');
    return conflicts;
}
function settingsPatch() {
    const patch = {};
    if (settingsDraft.dirty.gold) {
        const amount = Number(settingsDraft.gold);
        if (settingsDraft.gold.trim() === '' || !Number.isFinite(amount) || amount < 0) throw Error('Enter a valid gold amount.');
        patch.gold_cp = Math.round(amount * 100);
    }
    if (settingsDraft.dirty.persuasion) {
        if (settingsDraft.persuasion.trim() === '') throw Error('Enter a whole-number Persuasion bonus.');
        patch.persuasion = Number(settingsDraft.persuasion);
    }
    if (settingsDraft.dirty.requirements) patch.requirements = settingsDraft.requirements.slice();
    return patch;
}
function renderSettings() {
    rebaseSettingsDraft();
    byId('gold').value = settingsDraft.gold; byId('persuasion').value = settingsDraft.persuasion;
    const conflicts = settingsConflicts();
    byId('settings-conflict').hidden = !conflicts.length;
    byId('settings-conflict').textContent = conflicts.length ? 'Your ' + conflicts.join(', ') + ' changed elsewhere while you had unsaved edits. Saving will ask before replacing the current value.' : '';
    const root = byId('requirements'); root.replaceChildren();
    [...new Set(data.recipes.concat(data.modifications || []).reduce((all, recipe) => all.concat(recipe.requirements), []))].sort().forEach(name => {
        const label = el('label', undefined, 'check'), input = el('input'); input.type = 'checkbox'; input.checked = settingsDraft.requirements.includes(name);
        input.onchange = () => {
            settingsDraft.requirements = settingsDraft.requirements.filter(value => value !== name); if (input.checked) settingsDraft.requirements.push(name);
            settingsDraft.dirty.requirements = !sameRequirements(settingsDraft.requirements, settingsDraft.base.requirements);
        };
        label.append(input, el('span', name)); root.appendChild(label);
    });
}
function refreshInbox() {
    try { inbox = JSON.parse(Workshop.pendingTransfers() || '[]'); } catch (error) { inbox = []; }
    const root = byId('incoming-transfers'); root.replaceChildren(); root.hidden = !inbox.length;
    if (!inbox.length) return;
    root.appendChild(el('h3', 'Incoming item transfers'));
    inbox.forEach(envelope => {
        const item = data.items.find(row => row.catalog_item_id === envelope.catalog_item_id), row = el('div', undefined, 'gather-row'); row.dataset.receiptId = envelope.id;
        row.append(el('span', envelope.quantity + ' × ' + (item ? item.name : envelope.catalog_item_id) + ' from Arms and Equipment'), button('Accept transfer', () => {
            if (!confirm('Accept these items into Crafttable? The receipt can only be accepted once.')) return;
            const accepted = state.transfers.some(receipt => (receipt.envelope || receipt).id === envelope.id);
            if (!accepted) commit(engine.receiveTransfer(state, envelope));
            const error = Workshop.ackTransfer(envelope.id); if (error) throw Error(error); refreshInbox(); notice(accepted ? 'This receipt was already accepted; the pending copy was cleared.' : 'Transfer accepted and recorded in History.');
        })); root.appendChild(row);
    });
}
function refresh() {
    byId('rules-scope').textContent = state.mode === 'all' ? 'All libraries · Each recipe keeps its own rules and ingredients. BG3 tabletop use requires DM approval.' : state.mode === 'bg3' ? 'BG3 game alchemy · Tabletop use requires your DM’s approval.' : 'D&D 2024 crafting · Reviewed solo recipes; the DM determines material and recipe availability.';
    byId('mode').value = state.mode; byId('wallet').textContent = money(state.gold_cp);
    byId('project-count').textContent = (state.projects.filter(project => project.status === 'active').length + (state.equipment_projects || []).filter(project => project.status === 'active').length) || '';
    byId('plan-count').textContent = state.plans.length || '';
    ({recipes: renderRecipes, plans: renderPlans, supplies: renderSupplies, projects: renderProjects, shops: renderShops, history: renderHistory, settings: renderSettings})[view]();
}
function setDiscovery(ready) { readyOnly = ready; byId('can-make').classList.toggle('active', ready); byId('want-make').classList.toggle('active', !ready); }
function clearRecipeFilters() { ['search', 'category', 'tool-filter', 'time-filter'].forEach(id => { byId(id).value = ''; }); }
async function start() {
    const response = await fetch('crafting.json'); if (!response.ok) throw Error('The crafting content could not be loaded.');
    data = await response.json(); engine = CraftEngine.create(data);
    const saved = Workshop.load(), prior = saved ? JSON.parse(saved) : null;
    state = prior ? engine.migrate(prior) : engine.fresh();
    // Persist an adopted legacy project's agreement once, before later content updates.
    if (prior && (prior.schema_version !== state.schema_version || prior.rules_view_version !== state.rules_view_version)) {
        const migrated = clone(state); migrated.revision = state.revision + 1;
        const error = Workshop.save(JSON.stringify(migrated), state.revision);
        if (error) throw Error('The workshop upgrade could not be saved. ' + error);
        state = migrated;
    }
    try { const detailResponse = await fetch('item-details.json'); if (detailResponse.ok) { const detailPack = await detailResponse.json(); details = detailPack.items || {}; (detailPack.attributions || []).forEach(credit => { const panel = byId('rules-credits'); panel.appendChild(el('p', credit.text)); source(panel, credit.source_url, 'SRD 5.2.1 source'); source(panel, credit.license_url, 'Creative Commons Attribution 4.0 license'); }); } } catch (error) { /* The native companion and source link remain available. */ }
    try {
        const directoryResponse = await fetch('merchants.json');
        if (!directoryResponse.ok) throw Error('Merchant directory is unavailable.');
        const directory = await directoryResponse.json();
        if (directory.schema_version !== 1 || !['settings', 'regions', 'settlements', 'merchants'].every(key => Array.isArray(directory[key]))) throw Error('Merchant directory format is unsupported.');
        merchantDirectory = directory;
        const savedLocation = JSON.parse(Workshop.shopDefaults() || '{}');
        const restoredLocation = normalizedShopLocation(savedLocation);
        if (restoredLocation) shopLocation = restoredLocation;
        else byId('shop-location-status').textContent = 'The saved location is not in this directory. Showing All locations; choose and save a new default.';
    } catch (error) {
        shopLocation = {setting_id: '', region_id: '', settlement_id: ''};
        byId('shop-location-status').textContent = 'Location defaults could not be applied. Showing All locations. ' + error.message;
    }
    byId('shop-setting').onchange = () => safe(() => changeShopLocation({setting_id: byId('shop-setting').value, region_id: '', settlement_id: ''}));
    byId('shop-region').onchange = () => safe(() => changeShopLocation({setting_id: shopLocation.setting_id, region_id: byId('shop-region').value, settlement_id: ''}));
    byId('shop-town').onchange = () => safe(() => changeShopLocation({setting_id: shopLocation.setting_id, region_id: shopLocation.region_id, settlement_id: byId('shop-town').value}));
    byId('clear-shop-location').onclick = () => safe(clearShopLocation);
    byId('save-shop-location').onclick = () => safe(() => {
        const error = Workshop.saveShopDefaults(JSON.stringify(shopLocation)); if (error) throw Error(error);
        byId('shop-location-status').textContent = 'Shopping location saved as the default for the next launch.';
    });
    ['category', 'tool-filter'].forEach(id => {
        const values = id === 'category' ? [...new Set(data.recipes.map(recipe => recipe.category))] : [...new Set(data.recipes.reduce((all, recipe) => all.concat(recipe.requirements), []))];
        values.sort().forEach(value => { const option = el('option', value); option.value = value; byId(id).appendChild(option); });
    });
    document.querySelectorAll('nav button').forEach(node => { node.onclick = () => showView(node.dataset.view); });
    byId('mode').onchange = () => safe(() => commit(engine.setSettings(state, {mode: byId('mode').value})));
    ['search', 'category', 'tool-filter', 'time-filter'].forEach(id => { byId(id).oninput = renderRecipes; });
    byId('clear-filters').onclick = () => { clearRecipeFilters(); renderRecipes(); };
    ['supply-search', 'owned-only'].forEach(id => { byId(id).oninput = renderSupplies; });
    ['shop-search', 'shopping-only'].forEach(id => { byId(id).oninput = renderShops; });
    byId('can-make').onclick = () => { setDiscovery(true); renderRecipes(); }; byId('want-make').onclick = () => { setDiscovery(false); renderRecipes(); };
    byId('plans-shop').onclick = () => { selectedShop = 'all'; byId('shop-search').value = ''; byId('shopping-only').checked = true; showView('shops'); };
    byId('fill-basket').onclick = () => safe(fillBasket);
    byId('detail-close').onclick = closeDetail; byId('detail-backdrop').onclick = event => { if (event.target === byId('detail-backdrop')) closeDetail(); };
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') closeDetail();
        if (event.key === 'Tab' && !byId('detail-backdrop').hidden) {
            const focusables = Array.from(byId('detail').querySelectorAll('button:not([disabled]),input:not([disabled]),textarea:not([disabled]),select,a[href]'));
            const first = focusables[0], last = focusables[focusables.length - 1];
            if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
            if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
        }
    });
    byId('sample').onclick = () => safe(() => {
        if (state.mode === 'dnd-2024' && !confirm('Sample ingredients demonstrate BG3 alchemy. Switch to BG3 and add three of each sample herb?')) return;
        let next = state.mode === 'all' ? clone(state) : engine.setSettings(state, {mode: 'bg3'}); for (const key of ['rogues','mugwort','balsam','bullywug','mergrass']) next = engine.setQuantity(next, 'bg3:' + key, (next.inventory['bg3:' + key] || 0) + 3);
        commit(next); notice('Added three of each BG3 sample herb. Sample additions are labeled manual adjustments in History.');
    });
    byId('gold').oninput = () => { if (settingsDraft) { settingsDraft.gold = byId('gold').value; settingsDraft.dirty.gold = settingsDraft.gold.trim() === '' || Math.round(Number(settingsDraft.gold) * 100) !== settingsDraft.base.gold_cp; } };
    byId('persuasion').oninput = () => { if (settingsDraft) { settingsDraft.persuasion = byId('persuasion').value; settingsDraft.dirty.persuasion = settingsDraft.persuasion.trim() === '' || Number(settingsDraft.persuasion) !== settingsDraft.base.persuasion; } };
    byId('save-settings').onclick = () => safe(() => {
        // Read the live controls as well as input events for keyboard/autofill changes.
        byId('gold').oninput(); byId('persuasion').oninput();
        const patch = settingsPatch(), conflicts = settingsConflicts();
        if (conflicts.length && !confirm('The current ' + conflicts.join(', ') + ' changed since you began editing. Replace it with your unsaved edit? Current purse: ' + money(state.gold_cp) + '.')) return;
        const next = engine.setSettings(state, patch);
        commit(next); settingsDraft = null; if (view === 'settings') renderSettings(); notice('Your edited workshop fields were saved.');
    });
    byId('export').onclick = () => Workshop.share(JSON.stringify(state, null, 2));
    byId('restore').onclick = () => safe(() => {
        const restored = engine.migrate(JSON.parse(byId('restore-text').value));
        if (!confirm('Replace this Crafttable workshop with the pasted backup?')) return;
        commit(restored); settingsDraft = null; if (view === 'settings') renderSettings(); refreshInbox(); notice('Backup restored.');
    });
    window.addEventListener('focus', () => { if (view === 'shops') renderShops(); refreshInbox(); });
    window.addEventListener('workshop-transfer', refreshInbox);
    const credits = byId('art-credits'); source(credits, 'https://game-icons.net/', 'Generic item icons by Lorc, Delapouite, Willdabeast and Carl Olsen · Game-icons.net'); source(credits, 'https://creativecommons.org/licenses/by/3.0/', 'CC BY 3.0 · unchanged icons');
    refresh(); refreshInbox();
    if (location.hash) openRecipe(decodeURIComponent(location.hash.slice(1)));
}
start().catch(error => {
    window.KahnLibraryRuntimeError='Unable to open your workshop. '+error.message;
    byId('recipes').replaceChildren(el('div', window.KahnLibraryRuntimeError+' Your saved data is still on this device.', 'empty'));
    window.dispatchEvent(new CustomEvent('shared-content-runtime-error',{detail:{message:window.KahnLibraryRuntimeError}}));
});
