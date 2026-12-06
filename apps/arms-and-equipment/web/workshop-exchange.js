/* Explicit owned-item exchange; catalog records are never modified. */
(function () {
    'use strict';
    if (!window.Armory || !Armory.workshopBag) return;
    function node(tag, text) { const n=document.createElement(tag); if(text!==undefined)n.textContent=text; return n; }
    const overlay=node('section'); overlay.id='workshop-bag'; overlay.hidden=true;
    overlay.setAttribute('role','dialog'); overlay.setAttribute('aria-modal','true'); overlay.setAttribute('aria-label','Workshop bag');
    const panel=node('div'); panel.className='workshop-bag-panel'; overlay.appendChild(panel); document.body.appendChild(overlay);
    function message(error) { status.textContent=error || 'Workshop bag saved.'; }
    let status=node('p');
    function read() { const state=JSON.parse(Armory.workshopBag()); if(state.error)throw Error(state.error); return state; }
    let itemNames=new Map();
    function item(id) { if(itemNames.has(id))return itemNames.get(id);const value=JSON.parse(Armory.item(id));const name=value.name||id;itemNames.set(id,name);return name; }
    function action(text,run) { const b=node('button',text); b.onclick=()=>{try{run();}catch(error){message(error.message);}}; return b; }
    function render() {
        itemNames=new Map(); // One canonical label lookup per ID in this rendering.
        while(panel.firstChild)panel.removeChild(panel.firstChild);
        panel.appendChild(action('Close',()=>{overlay.hidden=true;}));
        panel.appendChild(node('h2','Workshop bag'));
        panel.appendChild(node('p','Owned quantities for crafting exchange. Adding a catalog item here is a manual character-sheet adjustment, not a purchase. Sending removes it here and leaves a receipt you can resend safely.'));
        status=node('p'); status.setAttribute('role','status'); panel.appendChild(status);
        const bag=read(); const incoming=JSON.parse(Armory.workshopPending());
        incoming.forEach(receipt=>{
            const card=node('article');card.className='workshop-bag-row';card.dataset.receiptId=receipt.id;
            card.appendChild(node('h3','Incoming: '+receipt.quantity+' × '+item(receipt.catalog_item_id)));
            card.appendChild(node('p','From Crafttable · receipt '+receipt.id));
            card.appendChild(action('Accept into owned bag',()=>{
                const error=Armory.acceptWorkshopTransfer(receipt.id);render();message(error||'Transfer accepted.');
            }));panel.appendChild(card);
        });
        const selectedId=typeof selected==='string'?selected:'';
        const selectedSupported=selectedId && Armory.supportsWorkshopItem(selectedId);
        if(selectedSupported) {
            const card=node('article');card.className='workshop-bag-row'; card.appendChild(node('h3','Record owned: '+item(selectedId)));
            const label=node('label','Owned quantity (manual adjustment)'); const qty=node('input');qty.type='number';qty.min=0;qty.max=1000000;qty.value=bag.inventory[selectedId]||0;label.appendChild(qty);card.appendChild(label);
            card.appendChild(action('Set owned quantity',()=>{
                const amount=Number(qty.value); if(!Number.isInteger(amount)||amount<0||amount>1000000)throw Error('Use a whole quantity from 0 to 1,000,000.');
                const error=Armory.setWorkshopQuantity(selectedId,amount);render();message(error);
            }));panel.appendChild(card);
        }
        if(selectedId && !selectedSupported) {
            panel.appendChild(node('p',item(selectedId)+' is outside the installed Crafttable pack. You can read its full catalog entry, but it cannot be added to this crafting-exchange bag yet.'));
        }
        const entries=Object.keys(bag.inventory).filter(id=>bag.inventory[id]>0);
        if(!entries.length)panel.appendChild(node('p','No owned items yet. Accept an incoming transfer, or inspect a supported catalog item and reopen Workshop bag to record what your character already owns.'));
        entries.forEach(id=>{
            const card=node('article');card.className='workshop-bag-row';card.dataset.catalogId=id;card.appendChild(node('h3',bag.inventory[id]+' × '+item(id)));
            card.appendChild(action('Inspect item',()=>{overlay.hidden=true;inspect(id,document.getElementById('open-workshop-bag'));}));
            const label=node('label','Quantity to move');const qty=node('input');qty.type='number';qty.min=1;qty.max=bag.inventory[id];qty.value=1;label.appendChild(qty);card.appendChild(label);
            const send=action('Send to Crafttable',()=>{
                const amount=Number(qty.value);if(!Number.isInteger(amount)||amount<1||amount>bag.inventory[id])throw Error('Choose a valid owned quantity.');
                if(!confirm('Move '+amount+' × '+item(id)+' out of this bag into Crafttable?'))return;
                const error=Armory.sendWorkshopItem(id,amount);render();message(error||'Sent. Accept it in Crafttable’s inbox.');
            });send.disabled=!Armory.canSendToCrafttable();card.appendChild(send);panel.appendChild(card);
        });
        if(!Armory.canSendToCrafttable()) {
            let hasCompanion=false;try{hasCompanion=!!JSON.parse(Armory.contentInfo()).companion.manifest;}catch(error){}
            panel.appendChild(node('p',hasCompanion?'The apps have different libraries. Open About this app and use the companion’s library before moving items.':'Install the shared-library Crafttable companion, then match both libraries in About this app.'));
        }
        const outgoing=Object.keys(bag.sent);
        if(outgoing.length)panel.appendChild(node('h3','Outgoing receipts'));
        outgoing.forEach(id=>{const row=bag.sent[id];const card=node('article');card.className='workshop-bag-row';card.appendChild(node('p',row.quantity+' × '+item(row.catalog_item_id)+' · '+id));card.appendChild(action('Resend same receipt',()=>message(Armory.resendWorkshopTransfer(id)||'Sent again. A receipt can only be accepted once.')));panel.appendChild(card);});
        if(bag.history.length){panel.appendChild(node('h3','Bag history'));bag.history.slice().reverse().forEach(row=>panel.appendChild(node('p',row.kind+' · '+item(row.catalog_item_id)+' · '+row.before+' → '+row.after)));}
    }
    const previousClose=window.closeInspection;
    window.closeInspection=function(){if(!overlay.hidden){overlay.hidden=true;return true;}return previousClose?previousClose():false;};
    document.getElementById('open-workshop-bag').onclick=()=>{overlay.hidden=false;render();};
    function receive() {
        const requested=Armory.exchangeItemRequest();
        if(requested){overlay.hidden=true;inspect(requested,document.getElementById('open-workshop-bag'));}
        else if(JSON.parse(Armory.workshopPending()).length){overlay.hidden=false;render();}
    }
    // Native receipts are persisted before this notification. Coalesce a burst
    // instead of rebuilding every growing inbox once per incoming Intent.
    let receiveTimer=null;
    function scheduleReceive() {
        if(receiveTimer!==null)clearTimeout(receiveTimer);
        receiveTimer=setTimeout(()=>{receiveTimer=null;receive();},100);
    }
    window.addEventListener('workshop-transfer',scheduleReceive);
    document.addEventListener('keydown',event=>{if(event.key==='Escape')overlay.hidden=true;});
    scheduleReceive();
})();
