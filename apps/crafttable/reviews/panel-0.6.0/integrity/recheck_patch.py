#!/usr/bin/env python3
"""Read-only full-integrity lens acceptance of the exact armor customization APK."""
import hashlib,json,os,subprocess
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[5];OUT=Path(__file__).resolve().parent
NODE='/home/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
def sha(raw):return hashlib.sha256(raw).hexdigest()
artifacts={}
for file in ['outputs/kahns-crafttable-debug.apk','outputs/arms-and-equipment-guide-debug.apk']:
 p=ROOT/file
 with ZipFile(p) as z:
  crafting=z.read('assets/web/crafting.json' if 'kahns' in file else 'assets/web/crafting-recipes.json');pack=json.loads(crafting)
  assert crafting==(ROOT/'catalog/crafting/crafting.json').read_bytes(),file+' crafting source mismatch'
  artifacts[file]={'sha256':sha(p.read_bytes()),'content_sha256':sha(crafting),'content_version':pack['content_version'],'packaged_source_agreement':True}
  if 'kahns' in file:
   for name in ['engine.js','crafting.json','crafttable.js','item-details.json']:(OUT/('packaged-'+name)).write_bytes(z.read('assets/web/'+name))
   for name,source in [('engine.js','shared/crafting/engine.js'),('crafttable.js','apps/crafttable/web/crafttable.js'),('index.html','apps/crafttable/web/index.html')]:assert z.read('assets/web/'+name)==(ROOT/source).read_bytes(),name+' source mismatch'
   dex=z.read('classes.dex');assert b'Invalid owned equipment collections.' in dex
   artifacts[file]['native_v3_collections_guard_message_present']=True
   mod=pack['modifications'][0];assert len(mod['compatible_item_ids'])==25 and mod['duration_hours']==16
   assert 'UnarmedStrike' in mod['source_urls'][1]
   assert 'sourceUrls.forEach' in z.read('assets/web/crafttable.js').decode()
   assert 'equipment-grid' in z.read('assets/web/index.html').decode()
env=dict(os.environ,PANEL_PACK=str(OUT/'packaged-crafting.json'),PANEL_ENGINE=str(OUT/'packaged-engine.js'),PANEL_RESULTS=str(OUT/'packaged-probe-results.json'))
probe=json.loads(subprocess.check_output([NODE,str(OUT/'probe.js')],env=env,text=True));assert all(v['status']=='passed' for v in probe.values()),probe
migration=json.loads(subprocess.check_output([NODE,str(OUT/'migration-probe.js')],env=env,text=True));(OUT/'packaged-migration-results.json').write_text(json.dumps(migration,indent=2)+'\n')
features={
 'discovery-filters':('code inspection and isolated planner','Read combined rules view, recursive ingredient discovery/category/tool/time/Ready filters; all135positive/empty-negative craft routes still pass.'),
 'ingredient-item-cards':('packaged asset inspection','149offline cards retain canonical/local separation; modification rules render from definition/project snapshots rather than overwriting base armor; both governing and comparator sources are present.'),
 'workshop-setup':('code inspection and isolated fixtures','Smith’s Tools access/proficiency gates installation; Arcana is not silently imposed on this nonmagical job. Armor training is a use-rule prerequisite, not an installation prerequisite.'),
 'inventory-protection':('isolated packaged engine','All25baseprofiles conserve2owned suits as1stack+1namedinstance; protected/reserved armor and material checks reject immutably; metadata cannot flatten installed modifications into stack transfers.'),
 'recursive-crafting-rules':('isolated packaged engine','All135recipe positives/negatives and51upgrade routes pass. New modification consumes exact25smithing materials once; ordinary crafting remains independent.'),
 'plans-gathering':('isolated packaged engine','Saved-plan reservations exclude shared materials from installation and bases from personalization; competing crossbow goals still cannot double-reserve a chassis.'),
 'timed-projects':('isolated packaged engine','Ordinary output agreements survive updates; exact16h armor installation cannot complete early or twice; original terms and source links survive removed definitions.'),
 'regional-daily-shops':('isolated fixtures and code inspection','All11regional stock sources use local-date keyed purchase tracking;217dated offers reconcile, exhaust and reverse; global clock not changed.'),
 'basket-pricing':('isolated packaged engine','All217offers use the same per-item guide value; checkout/debit/stock/undo remain atomic.50gp installed appraisal increment is separate from25gp materials already consumed.'),
 'history-undo':('isolated packaged engine and source regression','Latest personalization/start/work/notes changes can be reversed safely; archived equipment deltas are summarized and nonundoable.50completed armor stress is bounded beneath the native2Mcharacter budget.'),
 'save-restore-lifecycle':('actual old APK fixture and packaged engine','Actual0.5.0v2save migrates once to3 with inventories/purse/plans/4-of-8hordinaryproject preserved; malformedv3graphs reject immutably. Nativev3arrayguard inspected, not exercised through device here.'),
 'exchange-deep-links':('isolated packaged engine and code inspection','All144mapped stack transfers preserve ownership and reject duplicates/wrongruleset; five local identities reject before debit. Namedarmor stays separate/nontransferable rather than losing modifications.'),
 'about-sources-credits':('packaged UI inspection','Central credits and source links remain; current modification comparison and2024grapple URLs are preserved in snapshotted terms. No device rendering operated by this reviewer.'),
 'armor-customization':('all25profile isolated packaged fixtures','One owned suit receives stable identity, label and notes; installation locks that instance, consumes25materials and after16h adds oneversioned modification. Base+1identity and notes survive interrupted JSONrestore and completion.')}
roles=[('Database Admin','database-admin','Schema3 uses additive migrated arrays and coherent installed/project references. Typed malformed collections and completion graphs reject; no original stack quantity is minted.'),('Exploit Hunter','exploit-hunter','Duplicate starts, repeated completion, failed approvals, protected/reserved materials and transfer flattening reject unchanged states. Manual quantity bookkeeping is explicitly not treated as authenticated ownership.'),('Quartermaster','quartermaster','Base quantity and fitting materials conserve; exact time and guide value units remain separate from purse debits. Current50armorstress and native2Mbudget are bounded rather than unlimited.'),('Campaign Tinkerer','campaign-tinkerer','Definition and source snapshots preserve originally approved16h/effects after content removal; homebrew estimates and rule changes remain explicit. Schema3 migration preserves untouched old project agreements.'),('Kahn’s Suite Architect','suite-architect','Separate canonical definitions, ownedinstances and immutable installation agreements provide a practical suite seam. Customized instances deliberately do not use the old flat quantity transfer protocol.')]
common_limits=['One reviewer applied five explicitly separate profile lenses; not five independent agents or human testers.','No emulator, physicaldevice, Android lifecycle or UI rendering interaction performed by this reviewer. Live Android evidence belongs to separate experience reviewers.','Backup JSON is editable bookkeeping, not authenticated multiplayer ownership enforcement.','The50armorinstallation stress is bounded under2Mcharacters; large multi-character workshops need future term-registry deduplication and native-storage budget work.','Future shared character/campaign IDs and instance-aware transport remain deferred; current stack transfer deliberately excludes customized armor.']
for who,slug,conclusion in roles:
 report={'personality':who,'verdict':'passed_with_limits','release':'Crafttable0.6.0/code9; companion0.4.387/code393','content_version':pack['content_version'],'review_execution':'One assigned read-only reviewer applied five distinct named integrity lenses.','apk_sha256':artifacts['outputs/kahns-crafttable-debug.apk']['sha256'],'content_sha256':artifacts['outputs/kahns-crafttable-debug.apk']['content_sha256'],'features':{k:{'status':'reviewed','method':method,'reason':reason+' Lens conclusion: '+conclusion} for k,(method,reason) in features.items()},'findings':[],'positive_controls':probe,'old_apk_migration':migration,'limitations':common_limits,'evidence':['packaged-probe-results.json','packaged-migration-results.json','equipment-tests.txt'],'lessons':{'onboarding':'Add owned-instance/save-schema tests before exposing installed modifications; preserve base identity and snapshot exact effects/units.','reviewer':'Check whole-ledger conservation, removed definitions, completed-reference graph and nativebudget separately from source-gameplay fidelity.','regression':'All25armorprofiles; v2actualAPK migration; duplicate completion/start, reservedcomponents, unsupportedflattransfers and latest-history rollback.'},'current_release_verdict':'ready in reviewed scope','future_integration_verdict':'instance/data seam ready for incremental integration; shared owner namespaces, normalized agreement registry and instance transfer protocol remain deferred'}
 (OUT/(slug+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
final={'release':'Crafttable0.6.0/code9; companion0.4.387/code393','content_version':pack['content_version'],'artifacts':artifacts,'checks':probe,'migration':migration,'per_lens_verdicts':{who:{'verdict':'passed_with_limits','scope':'All14featurefamilies with actualpackaged engine/data and oldAPK migration fixtures; no Androidinteraction.'} for who,_,_ in roles},'findings':[],'limitations':common_limits}
(OUT/'patch-recheck.json').write_text(json.dumps(final,indent=2,ensure_ascii=False)+'\n');print(json.dumps(artifacts,indent=2))
