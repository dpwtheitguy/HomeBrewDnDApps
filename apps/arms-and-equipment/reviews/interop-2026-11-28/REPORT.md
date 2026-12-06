# Armory and Crafttable: 1,000-item interoperability regression

The current pair passes the focused interoperability checks: **Armory 0.4.389 / code395** with **Crafttable 0.6.1 / code10**. The sample is reproducible and covers 19 sources and 43 item types. This is not blanket certification of every item's source fidelity or pricing. One Armory-only family-pricing finding remains open, described below.

| Coverage | Result |
|---|---|
| Selected Armory entries | 1,000 distinct stable IDs out of 3,352 |
| Shared supported entries | All 144 mappings included and tested in both native directions |
| Entries outside Crafttable's current pack | All 856 reject recording/sending without inventory mutation; incoming engine rejection also checked |
| Actual Android card capture | 1,000 wide + 1,000 compact: zero navigation, measured overflow, leaked-markup or checked-panel mismatches |
| Native transport matrix | Seven groups passed: quantities 1/2/3, replay, duplicate acceptance and restart persistence |
| Practical cross-app crafting | Longsword→80-hour +1enchantment→Armory; Rogue's Morsel/Mergrass→recursive Healing Potion→Armory |
| Existing pair acceptance | All 13 feature groups passed on the current APK pair |
| Unit/content/schema/engine suites | All 16 passed, zero failures or unexpected skips |
| Focused actual Android UI | Nine groups passed, including copy payload, unsupported controls, recipe limits and 360px layout |

Counts overlap; they are methods and coverage, not additive unique test cases.

## Findings fixed

- **Unsupported ownership affordance:** Armory offered an owned-quantity adjustment on items outside the installed crafting pack. Native code safely rejected it, but the UI was misleading. The bridge now exposes membership and the UI explains the limitation before offering an action.
- **Transfer burst responsiveness:**144 incoming transfers persisted correctly but repeated inbox rebuilding stalled the original UI beyond 20 seconds. Notifications now coalesce; all 144 native round trips and replay/restart checks passed again. A deliberately large bag with 144 owned entries, 144 outgoing receipts and 432history entries rendered in approximately 0.92 seconds on the emulator. This is not a physical-tablet performance guarantee.
- **Shared rules clarifications:** Armory omitted BG3 details already present in Crafttable, including Mind Reading dialogue risks and Simple Toxin's implementation exception. Both consumers now use the same authored, pinned-source clarification file. Original catalog/source records remain unchanged.
- **Yellow Musk Creeper summary:** the visible Armory summary skipped the intermediate salts. The corrected summary matches the full recipe, includes source references and reaches the copy/export payload. Two source links initially ran together; a targeted 360px capture verified numbered, separated links and no clipping after correction.
- **Recipe prerequisites:** Armory's linked crafting panels omitted the common BG3 known-recipe/out-of-combat/DM-approval limits and some physical-material confirmations. Actual consumers now disclose them; all 26 BG3 recipe panels and 10 linked physical-material routes passed targeted execution checks.

The initial six apparent price conflicts were false positives from comparing dormant fallback fields. Effective prices use source_value_cp before price_cp, and all 144 shared effective prices agree. Six Blinsky descriptions also correctly use their existing reference-note fallback; no fabricated descriptions were added.

## Open Armory-only finding

**Potion of Giant Strength**, stable ID `open5e-srd-2024:srd-2024_potion-of-giant-strength`, is a family entry spanning several rarities, yet its card presents a generic 50 gp category appraisal. The low-confidence label does not identify a subtype. It needs consistent variant-aware pricing across details, search/budget filters and shop quotes, rather than only a cosmetic table.

The item is outside Crafttable's supported pack, so it cannot create a cross-app quote or transfer conflict in this tested pair. It remains an open Armory-content issue, not a passed pricing check. Source review and suggested variant treatment are retained in the content reviewer reports. No guessed prices were inserted during this regression.

## Review methods and limits

Three delegated agents applied eleven distinct lenses with separate reports: Player, DM, Rules Lawyer, Legacy Converter, Database Admin, Suite Architect, Quartermaster, Exploit Hunter, Visual Presentation, Device/Platform and Apprentice Crafter. Every group reconciled the 1,000-ID inventory; no selected IDs were omitted. Root executed the full native matrix, pair acceptance, two crafting journeys and 2,000 card captures. The experience reviewer additionally operated the disposable emulator and manually inspected representative screenshots.

The Rules Lawyer checked 1,145 pinned reference digests across 930 cached revisions for 506 sampled BG3 records and inspected relevant primary pages for the cited corrections. Such checks establish preserved reference/consumer consistency; they are not 1,000 fresh manual sourcebook comparisons. Legacy profiles outside the supported crafting pack were reviewed as unsupported boundaries, without silently mapping cultural items to ordinary equivalents.

All device work used disposable headless API29 emulator-5584. The user's visible emulator, character/workshop saves, physical device and frozen Armory beta were not changed. Physical SM-T290 performance, API23 runtime, TalkBack and iOS remain unverified. Custom armor instances/local unmapped items retain their explicit transfer limitation. Future envelope units/content-version negotiation and large-history pagination remain recommendations.

Crafttable's approved 149-card asset and published APK remain byte-identical. The Armory companion supplies the new UI and shared clarifications; the frozen source archive is unchanged.

## Repeatable checks and lessons

- `scripts/sample_armory_crafttable_interop.py`: include every shared mapping before deterministic source/type sampling.
- `apps/arms-and-equipment/tests/crafttable_interop_android.py`: all-mapping real native bridge/intent/persistence matrix and unsupported negatives; bulk paths omit modal/button interaction and are labeled accordingly.
- `apps/arms-and-equipment/tests/crafttable_workflow_android.py`: actual confirmed crafting-and-return journeys on disposable fixtures.
- `scripts/check_all_records.py`: use the selected IDs as an imported-ID batch for complete wide/compact captures.
- `apps/crafttable/tests/shared_item_clarifications.test.py` and `.test.js`: exact shared-card parity, common recipe prerequisites, source preservation and readable source labels.
- `apps/arms-and-equipment/tests/workshop_exchange_burst.test.js`: finite notification bursts rebuild once while retaining receipts and the latest item request.
- `scripts/check_armory_crafttable_interop.py`: verify recorded sample/reviewer/evidence completeness and exact hashes. It does not run reviewers and deliberately does not grant full Armory-quality approval.

Skills and database/suite reviewer instructions now require effective-price checks, shared-consumer prerequisite parity, explicit unsupported boundaries, copy/export consistency and burst stress testing. The family-pricing finding is retained for the next Armory data-onboarding pass. See summary.json for the hashed reviewer reports and all original/final evidence.

The focused evidence gate passed before local publication of `builds/crafttable-companion-arms-and-equipment-debug.apk`. Its `.review.json` records this scope and the open Armory-only finding. The previous companion APK was archived; no Git push or user-device deployment was performed.
