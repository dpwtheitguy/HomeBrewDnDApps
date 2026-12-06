# Crafttable review personalities

The current core panel has sixteen personalities. Builder_Custom covers expressive item editing and transformation; Builder_minmax challenges gameplay combinations and power budgets. They extend the fourteen-lens roster used for releases through 0.6.0. The Legacy Converter also participates when an imported recipe or power needs a modern rules conversion.

| Personality | Profile or assignment | Main responsibility |
| --- | --- | --- |
| Player | `armory-combat-reviewer.toml`, assigned the Crafttable Player task | Practical crafting choices and usable outcomes |
| DM | `armory-combat-reviewer.toml`, assigned the Crafttable DM task | Ingredients, time, tools, availability and campaign adjudication |
| Rules Lawyer | `armory-rules-lawyer.toml` | Exact source fidelity, qualifiers and ruleset boundaries |
| Database Admin | `armory-database-admin.toml` | Pack/schema integrity, persistence, transactions and migrations |
| Visual Presentation | `armory-visual-reviewer.toml` | Rendered readability, hierarchy and compact/wide layouts |
| Exploit Hunter | `crafttable-exploit-hunter.toml` | Duplication, free purchases, forged saves and stock bypasses |
| Distracted Player | `crafttable-distracted-player.toml` | Interrupted tasks, drafts, repeated taps and Android lifecycle |
| Apprentice Crafter | `crafttable-apprentice-crafter.toml` | First-use understanding and actionable explanations |
| Quartermaster | `crafttable-quartermaster.toml` | Bulk planning, shared resources, shortages and accounting |
| Campaign Tinkerer | `crafttable-campaign-tinkerer.toml` | House-rule provenance, versioned project terms and future customization |
| Kahn’s Suite Architect | `kahns-suite-architect.toml` | Shared schemas, data ownership, modular UI, compatibility and future app consolidation |
| BG3 Tabletop Enthusiast | `crafttable-bg3-tabletop-enthusiast.toml` | Complete BG3 crafting loop, flavor, dependencies and clearly labeled tabletop adaptations |
| D&D 2024 Purist | `crafttable-dnd2024-purist.toml` | Official tabletop crafting completeness, exact requirements and protection against BG3 rules leaking into tabletop mode |
| Device & Platform Reviewer | `kahns-device-platform-reviewer.toml` | Responsive layouts, accessibility, older Android/WebView performance and future iOS host adapters |
| Builder_Custom | `crafttable-builder-custom.toml` | Prefix/suffix, insert/substitute/delete workflows, unique appearance and powers, identity and coherent recipe changes |
| Builder_minmax | `crafttable-builder-minmax.toml` | Strong legal builds, stacking, action economy, charges, attunement and whole-item power-budget loopholes |
| Legacy Converter, when applicable | `armory-legacy-converter.toml` | Playable 2024 conversions, balance and pricing |

Profiles live in the repository's `.codex/agents/` directory. When assigning a generic worker, provide its profile text and this guide. Existing Armory reviewers need an explicit Crafttable assignment: their Armory item-card command is not a Crafttable acceptance command. Do not require the new app to pass an unrelated catalog format.

## Review contract

Give each reviewer the app/APK version, content version, file or recipe scope and permitted test surface. Inspect the packaged assets when claiming a shipped-build result. Review implementation files read-only. Test mutated content and malformed backups in disposable fixtures. Never overwrite the user's save, change their clock, clear storage or interrupt their active emulator session. Interactive Android checks require an assigned test device/session. Coordinate access sequentially when reviewers share one emulator.

Use all sixteen core personalities for a full acceptance review, scheduling them in batches within available agent slots. A focused regression pass may assign only affected roles, but must state its narrower coverage. Profile creation alone does not mean that a review ran. Keep historical reports labeled with the roster that actually reviewed them.

For recipe imports, supply the exact batch ledger to every reviewer. The BG3 Tabletop Enthusiast and D&D 2024 Purist return dispositions for every assigned new finished recipe and extraction, and explicitly check cross-ruleset positive/negative controls. Native BG3 additions do not become official tabletop crafting rules by appearing in the same app. Missing optional conversions belong in the coverage backlog unless the release promises them.

The Suite Architect separately evaluates current-release readiness and future integration readiness. Its baseline is stable namespaced IDs, one explicit owner of each mutable quantity, versioned schema/content/transport contracts, explicit units and provenance, portable user saves, compatible module navigation and a documented migration route. Near-term recommendations should preserve independent APK testing. Future integration preferences alone do not require merging the apps now.

Every review returns:

1. Scope and evidence: recipes/IDs checked, source coverage, APK correspondence, viewports, and whether each result came from Android interaction, a rendered screenshot, an isolated engine reproduction or code inspection.
2. Findings: severity, affected IDs/files, initial state, exact actions, expected versus actual result, and evidence. Separate observed failures, code-path risks, policy questions and future design recommendations.
3. Positive and negative controls: a valid permitted action and a rejected action, including proof that rejection preserves state where relevant.
4. Lessons: one concrete onboarding check, reviewer instruction and deterministic regression per actionable finding. Keep source-dependent adjudication separate from machine-checkable invariants.
5. Verdict and limitations: passed, failed or unverified for the assigned scope. A clean automated run is not proof of complete gameplay fidelity.

## Carry forward the first review's lessons

Regress functioning native confirmation and cancellation, strict save-map types and JSON round trips, correct source-backed tool assignments, physical materials despite rounded-zero expense, draft preservation across tool toggles, recursive ingredient discovery, visible multi-batch operation counts, pinned active-project outputs across pack updates, required rendered fields and typed stock quantities, mode-aware samples and explicit estimated versus canonical prices. See `outputs/crafttable-0.1.0-qa/personality-review.json` for the initial local review evidence when available; it is a generated report, not a required checked-in fixture.

Existing engine and Android tests remain useful, but the new scenarios need their own reproductions before claiming regression coverage. Do not mark an open finding fixed merely because its check was added to this guide.

## Lessons from the 0.2.0 feature panel

Require long-session saves, not only fresh fixtures: 120 completed projects plus all history must stay within the native save budget and preserve the latest correction. Keep old project terms and historical proficiencies when recipe coverage changes. Test the untouched exported save; do not remove inconvenient fields from upgrade fixtures.

Test Setup across real purchases, genuinely dirty conflicting fields, native persistence failures and retries. Clear drafts only after persistence succeeds. Auxiliary gathering-list actions must preserve an existing basket on empty/no-offer results and explicitly confirm replacement. Check local/device date labels across history and merchants.

Exercise cold and warm deep links, repeated transfer delivery, and interruption after inventory commit but before transport acknowledgement. Screenshot the actual below-fold plan controls, gathering rows, populated basket/quotes, compact long-item inspection and receipt actions. Record whether each conclusion comes from source review, isolated reproduction or Android evidence; close cited findings through targeted rechecks rather than declaring the entire app defect-free.

## Lessons from the BG3 expansion and regional shops

Resolve named condition dependencies into operative gameplay details, including checks, failure outcomes and activation exceptions. A condition name alone is not a full power description. Verify every item activation mode, and never derive splash radius from a table’s ingredient count or the Throw action’s pickup radius. Reconcile raw-item descriptions with the actual extraction chain. Keep deferred candidates out of approved counts, data and screenshot worklists.

Use receipt identity to select transfer controls and assert acceptance; unrelated pending receipts are valid. Wait for a rendered control rather than assuming that a loaded WebView has finished its deferred UI initialization. Regional UI checks must cover the AND of ruleset and geography, basket preservation, out-of-area checkout blocking, scoped autofill, saved defaults, unknown-location recovery and both apps’ shared directory. Preserve monotonic content versions when reapplying an older approved import ledger.

Keep documentation links with gameplay while centralizing license/attribution notices in an accessible About & Credits section. Render both the clean item card and the consolidated credits at compact and wide sizes.

When upgrading a legacy save, persist the adopted project terms once before normal operation. Test two passive launches: schema and revision must not migrate again, while inventory, purse and promised outputs remain unchanged. Compare preserved original fields separately from intentionally added schema metadata.

The Device & Platform Reviewer records an explicit OS/WebView/viewport/density/font-scale matrix and separates real device measurements from code inspection. Portrait/landscape screenshots alone do not establish phone, low-memory or iOS support. Keep future host adapters separate from shared rules/data; incremental portability improvements do not require an immediate framework rewrite.

All is a browsing filter, never a third item ruleset or permission to blend ingredient identities. Regress fixed/family ingredient drilldowns, source badges, unchanged batch/options on return, generic-supply explanation and one-time filter preference migration. Universal pricing must use the same value in every merchant, preview, basket line and debit; legacy merchant modifiers and bargaining fields must not silently change it. The DM decides adjustments.

## Full feature review is part of release acceptance

Following the user's standing request, run all sixteen lenses before calling a new Crafttable feature complete. Cover the feature families in `feature-review-contract.json`, including existing flows affected by a shared engine or content change. Record an explicit disposition for each lens and family. Several lenses can be assigned to one agent in a constrained batch; keep their reports and verdicts separate and disclose that scheduling. A script does not impersonate reviewers.

Use the `crafttable-personality-review` skill and validate the aggregate evidence with `scripts/check_crafttable_personalities.py`. The validator rejects missing roles, omitted features, open findings, changed evidence and stale APK/content hashes. Original-build findings remain in their reports; close them with affected-reviewer rechecks and patched-build evidence. Passing automated tests alone never means the panel passed.

## Lessons from the +1 equipment panel

A shared type profile must preserve conditional benefits: shields require shield training for their AC bonus; do not replace this with suit-of-armor penalties or merely say to hold the shield. Source-check subtype exceptions against both the magic-tool table and the exact tool's Craft entry. Metal construction alone does not assign a firearm enchanting tool; show an explicit DM-approved route when the source leaves a gap.

Exercise a nonempty recipe with `physical_materials_required: true`, plus a recursive prerequisite with that flag. The engine must consume the schema's exact field name, block without confirmation, allow confirmation, and preserve state when rejected. Zero-input recipes alone do not expose field-name drift.

Treat shipped proficiency and approval identities as a stable vocabulary independent of current recipe coverage. Start a Shield/Pistol/Musket project, remove its recipe while retaining item definitions, reload the untouched save and complete the agreed output. Unknown invented requirement strings must still be rejected.

Shared BG3 recipe-known/out-of-combat/tabletop-approval assumptions belong in common rendering, including the oldest baseline recipes. Separate daily campaign shop stock from official magic-material availability checks. Validate user-facing minimum-version instructions against actual package version-code gates in both Java and JavaScript.

For responsive checks, wait for the resized Android WebView to settle before reporting clipping. Check inner text bounds and actual rendered content; lack of page overflow does not by itself prove readability. Keep transient emulator repaint artifacts separate from reproducible defects.

In All view, source-specific sample actions must describe the added items without claiming that the browsing mode changed. Measure secondary touch controls inside recipe dialogs as well as primary buttons. Expand About & Credits at compact width: literal attribution URLs must wrap. Compare child scrollWidth/clientWidth and the physical/layout viewport, because browser viewport expansion can conceal document overflow from an innerWidth-only assertion.

## Lessons from ordinary and cultural gear onboarding

An existing name is not enough to reuse an item identity: a BG3 +1 Katana and Mol's quest eyepatch are not ordinary tabletop bases. Cultural reskins retain an explicit base reference and complete combat rules. New unmapped definitions need full offline cards, inspection controls at both recipe and owned-item entry points, source-versus-homebrew provenance, and an honest transfer limitation. Unsupported transfers must reject before ownership changes.

Keep source facts separate from campaign supply conventions. The cited 2024 Rope has a listed cost and weight without a stated length; the 50-ft unit used by this launcher is an explicit campaign convention. Preserve that note in the recipe, source item and rendered card. A legacy weapon applicability table does not establish an official 2024 crafting price, mastery or automatic-return property.

Component assembly must consume its actual crossbow, hook and rope. Source each action, anchor check and range separately from ordinary crossbow combat; label authored load limits, recovery, absence of automatic reeling and valid targets. Check prepared-component time separately from the recursively crafted chain, including all prerequisite tools and per-batch physical materials.

Use the image manifest to verify credits for every icon actually shipped. Reused assets can still expose an old missing author. Evidence-gate unit tests should use isolated synthetic fixtures; changing the current APK must not invalidate tests that intentionally exercise the gate itself. Actual release approval remains bound to real reviewer reports and current fingerprints.

## Lessons from owned armor modifications

Armor customization is an explicit fourteenth feature family in the contract. Treat interchangeable inventory quantities and individual owned instances as different owners of the same base item: personalizing removes exactly one aggregate quantity; installing modifies that same instance, never mints another armor output. Preserve base catalog identity, magical AC, label and notes. Installed spike attacks do not inherit an armor AC bonus.

Migrate actual published v2 saves, not just fresh JSON: include old history before/after snapshots, active ordinary projects, reservations, purse and transfer receipts. Require a persisted schema-3 upgrade once, byte-stable second passive launch, and actual backup/restore of pending and completed modifications. Reject malformed instance/project graphs before saving. Keep the existing native preference store and signing identity.

Test materials reserved for saved plans and protected base quantities separately. Confirm duplicate/concurrent installation and repeat completion cannot consume or award twice; a removed or changed definition must not rewrite an agreed installation. Unsafe flattening to a plain catalog transfer must fail before ownership changes. Inspect latest safe undo and archived economic summaries with instances present, and state long-session save-budget limits explicitly.

Each standalone grapple-effect block should include wearing/training requirements. Keep the flat grapple rider distinct from the Strength-based weapon attack, including extra-damage and critical rules. Preserve every source URL in agreed snapshots and render both the legacy comparator and governing 2024 grapple source. Actual rule selection remains separate from crafting permission: smithing an armor modification does not itself grant armor training.


## Builder review scenarios

Builder_Custom exercises prefix/suffix, insert/substitute/delete and iterative save/cancel across names, notes, appearance, physical forms and powers where those controls exist. Verify the resulting identity, card, recipe bill and change history. A future blueprint scenario must not be represented as a successful action in the current armor-only customization UI.

Builder_minmax complements Exploit Hunter: minmax emphasizes rule interactions and power budgets; Exploit Hunter emphasizes ownership, stock, costs and transaction integrity. Include a strong legal case alongside a rejected stacking/trigger case. Powerful DM-approved artifacts are a distinct campaign policy, not automatically bugs. Unsupported cases remain coverage gaps.

### Builder_minmax regression lessons, 2026-11-28

Compare current pricing behavior with every active item appraisal note when a pricing policy changes. Retired bargaining copy is a content defect even when the numeric quote is correct. Preserve original evidence and migrate only active data/manifests; verify that gameplay fields and price numbers did not change.

For research power duplication, test renamed independent objects with inert annotations in addition to exact copies. A repeated Python object multiplied into a list preserves aliases: changing one copy can change both IDs and accidentally test identity duplication instead of mechanical duplication. Fingerprint recognized mechanical fields; arbitrary flavor or provenance fields must not disguise a duplicate. This structural check does not establish semantic equivalence of differently worded rules or prove whole-item power balance.

Keep final packaged rechecks separate from original failures. Builder reports must state whether a combat result came from rule-text/source comparison or actual implemented combat execution. Crafttable currently provides crafting and rule cards, not a combat simulator.

The current release contract requires 16 core reports across 14 feature families (224 explicit core dispositions), plus Legacy Converter when applicable. The existing 0.6.0 approval remains a historical fourteen-core-personality review; adding profiles does not mean the new reviewers have already run.


## Full regression lessons (2026-11-28)

Names need visible content, not merely a nonempty trimmed string. Reject invisible-only format/joiner/combining sequences atomically for both creation and editing; preserve meaningful Persian/Indic joiners, combining accents and emoji inside visible labels. Compare two identically based suits by stable instance ID throughout edits and installations. An original project title is an agreement snapshot; its current instance label must also be visible.

Universal pricing applies to explanatory metadata as well as numeric quote functions. Reject stale claims about bargaining, shop markups or merchant modifiers in active appraisal notes. Preserve source facts and historical evidence; normalize active campaign prose through a logged, idempotent migration.

Research composers must fingerprint recognized mechanical fields rather than whole dictionaries: adding a harmless annotation must not bypass duplicate-power policy. Positive annotation cases and semantic-copy negatives are both required. This protection does not prove paraphrased effects equivalent or establish balance for arbitrary DM-approved powers.

Run `scripts/run_crafttable_regression.py --suite unit --output OUTPUT` with a Python environment containing jsonschema; use the same command with `--suite android` only on disposable emulator-5584 with websocket-client installed. Retain first failures and rechecks. Derive current catalog/card counts from the approved pack (including local offline cards); report the installed version. Wait for the initialized WebView before handing a CDP context to a test. Do not retry economic actions to hide failures.


## Shared library review (0.7.0 onward)

The current core contract has sixteen lenses across fifteen feature families (240 core dispositions), plus Legacy Converter when applicable. Historical fourteen-family approvals retain their original scope. Every lens must explicitly cover shared-content-library, distinguishing source/isolated/native-Android evidence. Verify identical packaged and active library hashes in both apps, normalized-to-document and actual-engine agreement, update/cancel/sync/compatible rollback, private save preservation, old receipts and new before-debit compatibility, malformed ZIP/typed-data rejection, recovery with unusable content, and pending query generation leases. Do not accept a negative mutation test whose baseline was already invalid.

Coherent input can still be incompatible with the engine or existing saves. Include fractional work time, empty recipe outputs/modification rules and owned-armor eligibility changes. Preserve old named armor and snapshotted compatibility lists rather than pinning all future effect text. Price-index types must be INTEGER and filters must use the same effective guide value as shops. Future optional source definitions must not be presented as current implemented character features.
