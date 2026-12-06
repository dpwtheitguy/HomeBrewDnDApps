---
name: crafttable-personality-review
description: Run Kahn’s Crafttable feature acceptance with its sixteen review personalities, close findings and record build-specific evidence. Use for full-panel requests or pre-release feature reviews.
---

Read `apps/crafttable/tests/review-personalities.md` and `feature-review-contract.json` in the same directory. Profiles live in `.codex/agents/`. These are Crafttable feature reviews, not Armory catalog audits.

Assign every named lens; schedule within available agent slots. One agent may carry several explicitly separate perspectives, but identify that fact and give each a separate verdict. Review every feature family registered in the contract, including old features affected by a new recipe or shared-engine change. Each lens records applicability and evidence method rather than implying that source inspection was Android interaction. Legacy Converter joins when a legacy conversion is introduced.

Provide exact APK/content fingerprints, import ledgers and source scope. Compare packaged assets to implementation. Coordinate exclusive disposable-emulator access; protect the user's visible session and saves. Prefer isolated mutation fixtures for engine defects. Do not use passing tests or profile creation as a substitute for an actual reviewer turn.

Record findings before fixing them. Fix only owned implementation files. Add a deterministic regression for each machine-checkable mistake and a source/onboarding check for interpretive mistakes. Have affected reviewers recheck their cited failures; rerun the broader panel when changes materially expand scope. Label original-build observations and patched-build evidence separately. Future platform work may remain a stated limitation, not a fabricated pass.

Persist separate role reports plus an aggregate manifest under `apps/crafttable/reviews/`. The manifest follows the validator in `scripts/check_crafttable_personalities.py`: all sixteen named roles, every feature disposition, file-hashed reports, current APK/content hashes, issue resolutions with reviewer rechecks and lessons. Run:

```sh
python3 scripts/check_crafttable_personalities.py apps/crafttable/reviews/panel-VERSION/summary.json
```

This command checks evidence completeness and freshness. It does not run agents, decide source correctness or generate approvals. A missing reviewer, unexplained applicability exception, open actionable defect or stale build fails. Update the manifest after a rebuild only when supported by actual review or documented targeted rechecks. Include remaining device/source limits in the final report.

For ordinary/cultural gear, use the lessons in the review guide: do not reuse a magical or quest-item identity as a mundane base; inspect local cards from both recipes and owned supplies; qualify inferred units and legacy conversions; verify component conservation and explicit unsupported-transfer behavior. Include the Legacy Converter as a supplemental actual review when conversion is involved.

For uniformly shaped reports, `scripts/collect_crafttable_reviews.py PANEL --legacy-conversion` indexes actual existing reviewer reports and final rechecks. It rejects missing closure or stale final APK approval. The publish gate also checks the supplemental conversion review when required. Collection does not perform review.

Owned armor customization adds an explicit feature family. Regress actual published-v2-to-v3 saves with history, reservations, ordinary projects and receipts; personalization/installations must conserve the same named armor and snapshot their rules/source links. Check unsupported flattening, safe undo and the bounded native save budget. See the review guide for the complete scenarios.

Include Builder_Custom and Builder_minmax in each future full panel. Creative-edit checks must distinguish implemented customization from a proposed composer. Optimization checks must distinguish legal strong builds and explicit epic modes from broken stacking or action economy. Existing release reports keep their original reviewer roster; profile creation is not an executed review.

Regression lessons from the first sixteen-core panel: test visible Unicode names without stripping valid joiners, stale bargaining prose under universal prices, and semantic duplicate modules with inert annotations in the separate research composer. Preserve initial failures and final packaged rechecks. The reusable `scripts/run_crafttable_regression.py` records unit or disposable-emulator suites and exact artifact hashes; it cannot substitute for reviewer turns. See the dated lessons in the review guide.


For Armory/Crafttable interoperability samples, use `scripts/sample_armory_crafttable_interop.py` to include every mapped identity before stratifying remaining IDs by source/type. Preserve original and final APK hashes and the selected inventory. Run `apps/arms-and-equipment/tests/crafttable_interop_android.py` only on disposable emulator-5584: it clears QA fixtures and exercises real native bridges/intents for all mappings, safe negatives, replay and restart. It does not prove button/confirmation interaction; keep representative native-UI checks separate. Pass the sample as an imported-ID batch to check_all_records for complete wide/compact card captures.

Check effective prices through engine.price and actual shop quotes: source_value_cp takes precedence over fallback price_cp. Raw fallback differences alone are not price conflicts. Preserve source-game purchase/sell conventions separately from universal guide quotes. Require common BG3 recipe knowledge/out-of-combat/DM approval and physical-material gates in every consuming app. Use one versioned authored clarification layer for shared source-backed notes and summary corrections without mutating frozen source records. Check Copy/PDF description closures as well as visible cards.

Reject unsupported exchanges before ownership changes and hide unsupported owned-quantity affordances. Stress bursts of persisted transfer notifications as well as individual receipts: coalesce rendering without dropping native inbox entries, honor the latest item-inspection request, and prove both ledgers survive process death. A thousand screened/rendered records are not a claim that a thousand distinct source pages were freshly reconciled or that all thousand are craftable.

For shared-library or cross-app changes, read `docs/shared-content/regression-lessons.md` in the HomeBrewDnDApps workspace. It records the demonstrated semantic, projection, old-save and recovery failures and the corresponding reusable test tools. Check final packaged bytes in both apps; distinguish supported mappings from the full searchable catalog.
