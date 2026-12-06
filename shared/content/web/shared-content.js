(function () {
    'use strict';
    const bridge = window.Armory || window.Workshop;
    const mount = document.getElementById('about') || document.getElementById('about-credits');
    if (!mount || !bridge || !bridge.contentInfo) return;
    function node(tag, text) { const n=document.createElement(tag); if(text!==undefined)n.textContent=text; return n; }
    const section=node('section');section.id='shared-content-panel';section.className='shared-content-panel';
    section.appendChild(node('h3','Shared library'));
    section.appendChild(node('p','Both apps use the same item and crafting reference library. Library updates keep your owned items, notes and projects.'));
    const version=node('p'),compatibility=node('p'),status=node('p');status.id='shared-content-status';status.setAttribute('role','status');
    section.appendChild(version);section.appendChild(compatibility);
    const actions=node('div');actions.className='shared-content-actions';section.appendChild(actions);
    function run(method) {
        if (typeof settingsDraft!=='undefined' && settingsDraft && settingsDraft.dirty && Object.values(settingsDraft.dirty).some(Boolean)) {
            status.textContent='Save or discard your workshop setup changes before updating the library.';return;
        }
        try { status.textContent='';bridge[method](); } catch(error) { status.textContent=error.message; }
    }
    function action(label,method) { const b=node('button',label);b.type='button';b.onclick=()=>run(method);actions.appendChild(b);return b; }
    action('Import library update','chooseContentPack');
    action('Use included library','useBundledContent');
    const sync=action('Use companion’s library','syncContentFromCompanion');
    const rollback=action('Restore previous library','rollbackContent');
    const details=node('details');details.appendChild(node('summary','Library details'));const identity=node('p');identity.className='shared-content-fingerprint';details.appendChild(identity);section.appendChild(details);section.appendChild(status);mount.appendChild(section);
    function recover(message) {
        status.textContent=message+' Import a trusted update, copy the companion library, or use the included library to repair it. Your saved items and projects are kept separately.';
        if (!document.getElementById('shared-content-recovery')) {
            const recovery=node('article');recovery.id='shared-content-recovery';recovery.className='shared-content-recovery';
            recovery.appendChild(node('h2','Repair the reference library'));recovery.appendChild(section);
            document.body.insertBefore(recovery,document.body.firstChild);
        }
    }
    function refresh() {
        try {
            const info=JSON.parse(bridge.contentInfo());if(info.error)throw Error(info.error);
            const manifest=info.manifest || info;
            version.textContent='Library '+manifest.content_version;
            identity.textContent='Schema '+manifest.schema_version+' · '+manifest.database_sha256;
            rollback.disabled=!info.previous_available;
            const peer=info.companion || {};
            const compatible=peer.compatible===true || info.companion_compatible===true;
            const available=peer.available===true || !!peer.manifest || info.companion_available===true;
            sync.disabled=!available;
            compatibility.textContent=compatible?'Both apps are using the same library.':available?'The companion has a different library. Match the libraries before moving items.':'Install the companion app to share items and library updates.';
        } catch(error) {
            recover('The library could not be verified: '+error.message);
        }
    }
    window.addEventListener('shared-content-status',event=>{status.textContent=(event.detail||{}).message||'';refresh();});
    window.addEventListener('shared-content-runtime-error',event=>recover((event.detail||{}).message||'The saved workshop needs a compatible library.'));
    if(window.KahnLibraryRuntimeError)recover(window.KahnLibraryRuntimeError);
    mount.addEventListener('toggle',refresh);window.addEventListener('focus',refresh);refresh();
})();
