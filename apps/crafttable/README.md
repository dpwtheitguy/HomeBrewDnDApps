# Kahn’s Crafttable

Offline Android crafting app, package `org.kahns.crafttable`, Targets Android 6 and newer with an updated WebView; runtime acceptance is measured on API29. Version 0.6.1 keeps its inventory and projects separate from Arms and Equipment. Signed APK updates preserve private saves; the engine explicitly migrates the original v1 workshop format.

## The five implemented features

1. **Saved crafting plans:** store several targets and batch counts, prioritize them, protect ingredients and choose allowed substitutes. Owned inputs are reserved once across goals. The gathering list updates with inventory and purchases. Saving reserves; starting consumes.
2. **Merchant comparison and baskets:** compare eleven regional campaign supply shops, prepare a basket from shortages, edit quantities and confirm the complete quote. Checkout either saves all changes or none. Choose setting, region and town, and save a location default. Offers and gathering-list shopping follow that location; an out-of-area basket stays intact but cannot check out until its location is resolved. Daily stock uses the tablet date and preserves that date’s prior purchases. Prices are explicitly estimated appraisals using the published reference value when available or the guide estimate otherwise. Shop markups and automatic Persuasion discounts are disabled; DM adjustments remain manual.
3. **Reviewed recipe library:** 135 recipes: 26 BG3 extraction/brewing recipes, 50 mundane core weapon/armor profiles, tabletop Healing, 51 standard +1 equipment routes, and seven special-gear recipes. Search includes recursive ingredients; filters include category, tools, ruleset and maximum time. Shield +1 requires a supplied ordinary shield and an explicitly DM-approved enchanting tool route. Zero-rounded monetary cost still requires a physical-material confirmation for the selected batch count.
4. **Item inspection and companion exchange:** 149 offline cards (144 mapped profiles and five complete local definitions) include direct mechanics and matching packaged supplements, with sources. Open the matching full Armory item by stable ID. Explicit transfers remove owned quantity at the sender, retain a resendable receipt and require acceptance at the recipient. Armory 0.4.387 supports a separate Workshop bag; catalog records remain unchanged. Native acknowledgement receipts survive retries and interruptions. This is local bookkeeping, not authenticated multiplayer ownership enforcement.
5. **History and safe corrections:** purchases, crafting, work and manual adjustments retain exact changes. Only the latest unchanged eligible economic transaction can be reversed. Transfers cannot be reversed. Older events compact to deltas without deleting history or receipts. Projects retain their promised outputs/process text across recipe updates.

Canonical source values and campaign estimates are distinct. The source ledger is `catalog/crafting/source-review.json`; recipe facts use official 2024 Basic Rules and bg3.wiki references. Direct item inspection does not imply inclusion of the entire rulebook or independent rereview of every publisher page.

## Build and test

Build with `apps/crafttable/build.sh`; output: `outputs/kahns-crafttable-debug.apk`. The recipe source and schema are in `catalog/crafting/`; the shared engine is `shared/crafting/engine.js`. `scripts/build_crafting_details.py` validates and extracts mapped details from the catalog ZIP into the APK. Arms and Equipment embeds the same recipe pack on build.

Run the engine regressions with Node at `apps/crafttable/tests/engine.test.js`; run `python3 apps/crafttable/tests/content.test.py` and `python3 scripts/validate_crafting.py` for content checks. JSON Schema validation additionally runs when `jsonschema` is available; required field, reference, icon and dependency checks always run.

The Android suites `apps/crafttable/tests/v2_android_acceptance.py` and `exchange_recovery.py` require `websocket-client`, ADB, the built APKs, and the disposable `emulator-5584`. They exercise actual WebView controls, native confirmation/cancellation, APK update persistence, bidirectional transfers and a process interruption before receipt acknowledgement. They never target the user's tablet or the visible original emulator by default. Generated screenshots/results are under `outputs/crafttable-0.2.0-qa/`.

Version 0.2.0 validation: 28 engine regressions, nine content regressions and 14 Android acceptance groups passed. Endurance fixtures cover 120 completed projects with the latest valid correction below the native save budget. This is a tested workload, not unlimited storage.

The [review guide](tests/review-personalities.md) defines the fourteen reviewers, their evidence requirements and safe isolation. Kahn’s Suite Architect checks the path toward a future unified game app while preserving independent APK testing. The [release review](reviews/0.3.0.json) records findings, targeted rechecks and remaining nonblocking follow-ups.

See the [suite integration contract](../../docs/architecture/kahns-suite-integration.md) for ownership scopes, versions, units, capability IDs and migration fixtures recommended by the eleventh reviewer.

## Current expansion and regional merchants

Version 0.3.0 adds ten finished BG3 craftables: Speed, Invisibility, Animal Speaking, Mind Reading, Feather Fall, Superior Healing, Oil of Accuracy, Oil of Bane, Basic Poison and Simple Toxin. Eight raw-to-extract recipes provide their dependencies. Flying is deferred because its thrown splash footprint was not verified; it is not counted as an accepted recipe. The batch ledger pins 39 source records, including deferred-candidate research, and preserves all original 60 recipe records.

The shared merchant directory is `catalog/merchants/directory.json`, with its schema and `scripts/validate_merchants.py`. Twelve shared merchant identities connect eleven Crafttable shops and six existing Armory shop mappings across three settings, five regions and four towns. Original region-only shops keep a nullable town. Shared identity/location metadata does not synchronize inventories, purchases or stock policies. This is a reusable foundation for a future Shopping app.

Licensing and artwork attribution live under Setup → About & Credits. Gameplay source/documentation links remain on item cards. The generated detail pack retains centralized attribution metadata instead of repeating it in each item’s sections.

Historical 0.3.0 validation: 28 engine regressions, nine core content regressions, 11 BG3 batch regressions, nine merchant regressions and 40 Android acceptance groups passed. Additional Android suites are `bg3_batch_android.py`, `regional_android.py` and `presentation_android.py`; the batch compatibility check uses the locally archived 0.4.381 companion fixture. Generated evidence is under `outputs/crafttable-0.3.0-qa/`. Profiles for BG3 Tabletop Enthusiast and D&D 2024 Purist extend the roster to thirteen. Native game mechanics and official tabletop recipes remain separate.

## Integration boundaries

Stable catalog IDs connect the apps; each owns its private inventory. New recipe links use `crafttable://recipe/recipe:brew-healing` for cold and warm launches. Transfers are explicit, not background synchronization. Unsupported or uninstalled companions produce an explanation without silently discarding owned stock; a committed outgoing transfer remains in the outbox for safe resend.

Character/campaign profiles, custom recipes, online synchronization and a DM-controlled stock calendar remain future features. Existing Arms and Equipment beta artifacts are preserved; the exchange-enabled companion is packaged separately.

Launcher patch 0.2.1 uses adaptive/round icon resources with the suite’s dark backing, a themed monochrome layer and a pre-Android8 fallback. The resource build, signing and rendered API29 launcher were checked; the unchanged five-feature logic retains the 0.2.0 acceptance evidence.

## Usability patch 0.3.1

The Rules filter defaults to All for new workshops and once on upgrading older view preferences. Each recipe keeps its own ruleset, ingredients and output. Choosing a narrower filter is remembered thereafter. Ingredients, missing supplies, consumed materials and wildcard families open item details; Back to recipe retains batches and selected alternatives. Generic value-based supplies have their own explanatory cards.

Every merchant now uses the same standard item price. Published source value takes precedence, otherwise the existing guide estimate is used. Shop multipliers and Persuasion remain readable legacy metadata but no longer affect billing. The exchange-enabled Armory companion applies the same mapped reference values; DM adjustments are manual. The original frozen Armory beta is untouched.

The Device & Platform Reviewer is the fourteenth role. This patch passed 31 engine regressions, the existing 29 content/merchant regressions, and seven targeted Android acceptance groups, including 320px/360px phone layouts. These checks establish API29 emulator behavior, not physical low-memory Android or iOS compatibility.

### Full personality review before publishing features

All sixteen review lenses cover the current feature families; see `tests/review-personalities.md` and `tests/feature-review-contract.json`. The reusable skill is `docs/skills/crafttable-personality-review/SKILL.md`. Preserve original findings and record affected-reviewer rechecks of fixes. Automated tests and review coverage are separate evidence.

After the exact built APKs and content have final panel approval, publish the tester copies with:

```sh
python3 scripts/publish_crafttable_reviewed.py apps/crafttable/reviews/panel-0.6.0/summary.json
```

The command validates all sixteen reports, 224 explicit feature dispositions, resolved findings and current file fingerprints before copying either APK. A stale report fails; update review evidence through actual reviewer turns before publishing a new build. Local debug builds remain available for testing before review. This publishing helper does not push Git, install on a device or modify the frozen Armory beta.


## Special gear in 0.5.0

Craft an ordinary Eyepatch, Samurai Armor (Lamellar), Katana, Crossbow Grappling Launcher, Boomerang, Grappling Hook and Rope. Samurai armor is a declared Scale Mail reskin and the katana is a Longsword reskin. The boomerang and launcher have explicit modern adaptation/homebrew rules and estimated values. Ordinary eyepatches have no danger-detection enchantment. The five new local designs have complete offline cards but remain unmapped for Armory transfers; Rope and Grappling Hook retain their canonical mappings.

Wayfarer’s Workshop in Thyatis City offers these items and materials at standard guide prices. It is an original campaign merchant. The launcher consumes one real crossbow, hook, rope and 10 gp of mechanical materials; it takes 64 hours with those parts, or 104 hours including their preparation from raw supplies. Its full card covers loading, target/range, anchor checks, load limits, climbing and physical recovery. The 50-ft Rope unit is an explicit campaign convention, separate from published 2024 cost and weight.

The ledger is `catalog/crafting/batches/special-gear-2026-11-19.json`; reapplying `scripts/onboard_crafting_special_gear.py` preserves the original baseline and does not change completed pack bytes. Tests include `inline_cards.test.py`, `special_gear.test.py`, `special_gear_engine.test.js`, and `special_gear_android.py`. Full-panel evidence is under `reviews/panel-0.5.0/`, with the Legacy Converter supplementing the fourteen core roles.


## Owned armor customization in 0.6.0

In My supplies, record or craft an owned compatible armor piece, then choose **Customize one armor**. Set its name and notes to keep one suit as an individual instance. This removes one interchangeable quantity; it does not create another suit. Both ordinary and +1 armor identities are preserved, including the samurai lamellar profile.

Open that individual armor and choose **Add armor spikes**. Review the homebrew rules, confirm DM approval and Smith’s Tools proficiency/access, and supply 25 gp of suitable smithing materials. Installation takes 16 work hours, adds 3 lb and an estimated 50 gp of guide value. The exact suit is reserved during work. Complete it in Projects; the spikes are installed on that same instance once. The full rules distinguish a normal spike weapon attack (1d4 + Strength) from the once-per-own-turn successful-new-grapple rider (flat 1d4).

Save format 3 migrates old workshop formats without moving the SharedPreferences store or changing the app identity. Owned armor and installation projects retain snapshotted effects/source links; historical corrections include their ownership changes. Customized instances are protected from aggregate crafting and flattened Armory transfers. Ordinary remaining quantities retain normal transfers. Removal/salvage and a generic modification editor are not part of this release.

Definition and provenance: `catalog/crafting/crafting.json` → `modifications`, with batch ledger `catalog/crafting/batches/armor-spikes-2026-11-19.json`. Regression suites: `equipment_instances.test.js`, `armor_modification_content.test.py` and `armor_customization_android.py`. The original0.6.0 acceptance used fourteen core lenses plus Legacy Converter across fourteen feature families (196 core dispositions); the current regression requires sixteen core lenses. Fifty completed customized suits fit under the native 2 MB save budget in the recorded stress fixture; this is a bounded test, not an unlimited-storage guarantee.


The current testing roster includes **Builder_Custom** (creative item edits and transformations) and **Builder_minmax** (gameplay combination and power-budget abuse). Full acceptance requires both. The original published0.6.0 approval used fourteen core lenses; the 2026-11-28 regression now includes actual builder observations of the original package and final0.6.1 rechecks.


## Repeatable complete regression

Install `apps/crafttable/tests/requirements-qa.txt` in a Python virtual environment, then run `python scripts/run_crafttable_regression.py --suite unit --output outputs/YOUR-RUN/unit`. Use `--suite android` with a separate output folder for the actual Android matrix. It requires adb and the disposable headless emulator-5584; fixtures change that emulator’s workshop and companion bag. Never use the visible emulator or a user tablet. APK paths and their hashes are recorded in each run. Unexpected skipped tests fail the runner. Personality review remains a separate required step.

The 2026-11-28 review includes all sixteen core perspectives (224 feature dispositions) plus Legacy Converter. Builder_Custom and Builder_minmax had separate sustained exploratory rounds rather than sharing only the standard scripted cases. Original findings, fixes and final packaged rechecks are retained under `reviews/regression-2026-11-28/`. Version0.6.1 rejects invisible-only armor names and replaces outdated bargaining prose with universal-price explanations; the separate research composer also rejects duplicate mechanical modules disguised by annotations. No arbitrary magic-item composer is claimed as a shipped app feature.


The focused1,000-item Armory/Crafttable regression is recorded in `apps/arms-and-equipment/reviews/interop-2026-11-28/REPORT.md`. It tests all144current mappings plus856unsupported IDs,2,000rendered card states and two actual crafting-and-return journeys. The updated Armory interoperability test companion is0.4.389; Crafttable0.6.1 remains unchanged. The report explicitly retains an Armory-only Giant Strength family-pricing issue; it is not full Armory pricing certification. `scripts/check_armory_crafttable_interop.py` validates recorded evidence and `scripts/publish_armory_interop_reviewed.py` publishes only that test companion after the focused gate.
