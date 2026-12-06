---
name: check-all-records
description: Run full-catalog Armory acceptance with the Player, DM, Rules Lawyer, Database Admin and Visual Presentation reviewers.
---

Use the exact packaged ZIP and matching installed APK. Run `python3 scripts/check_all_records.py RELEASE.zip APP.apk --output OUTPUT_DIR` from the repository root to audit database structure and write the stable-ID inventory. Add `--serial EMULATOR` for an exact-search, stable-ID Android capture of every item. Use the WebSocket dependency from the existing Android QA harness. Use separate emulator sessions or run captures sequentially.

Give each reviewer the same inventory. Player and DM screen every live card and inspect flagged behavior. Rules Lawyer checks the exact SRD and pinned BG3 sources and logs unresolved source claims. Database Admin reconciles the packaged data, indices, and APK. Visual Presentation scans every rendered card for overflow and literal markup, then inspects representative screenshots in wide and compact views. A full-catalog capture does not prove every rule was manually reconciled.

Compare each role's evidence IDs with the inventory and identify omissions explicitly. Record the release, results and open issues. End the report with onboarding improvements for skills, agents and scripts. Apply a deterministic gate only where the assertion captures the actual source rule.

For legacy conversions, also run the Legacy Converter profile in `.codex/agents/armory-legacy-converter.toml` on every converted card. Record the modern rules comparator and review its gameplay translation separately from the Rules Lawyer's source fidelity verdict. For a pre-import review, scope the verdict to the draft and reserve rendered-card verification for onboarding.

Use the release capture to compare the exact visible panel against the source. On wide Android layouts, flag inspection width exceeding its scroll container even when compact rendering passes. For BG3, verify acquisition markers and mode-specific replacement before calling a variant ready. The import checks can flag either omission before packaging.

For a BG3 batch, log findings by individual grant and condition, including exact triggers, qualifiers, and item-specific behavior. Scan the visible rarity label separately from legitimate footnotes in rules text. Run the capture on both viewport sizes and treat reported overflow and leaked markup as acceptance failures.

For follow-up imports, rerun prior source-backed regressions on the live APK. Link the letter inventory with a disposition for every discovered stable ID. Check duplicate display names by stable ID and verify that canonical rarity agrees across SQLite and the rendered header.

For a letter-only acceptance run, pass `--batch-inventory catalog/research/bg3-batch-LETTER.json` to report and capture only imported IDs in that ledger. Reconcile every selected ID and keep reviewer findings scoped to that letter.

A combined ledger can use a letters array, for example [D, E]. For a scoped build verify excluded IDs are absent. Regress cited gameplay changes in the rendered row that a player will actually use. Report source-comparison coverage separately from automated all-ID checks.

For BG3 cards, compare the entire named rules panel against the packaged curated fields after the normal unit formatting. Keep targeted source assertions as a separate check. A correct rendered value can still be wrong against the source.

For a legacy batch, follow the GAZ1 regressions in [item onboarding](../armory-combat-qa/item-onboarding.md#legacy-review-regressions-from-gaz1). Validate the packaged ZIP schema by source ID before judging the rendered cards. Review the conversion findings report from each layout for missing or collapsed rules, missing modern links, price mismatches and stale placeholder status. The Player and DM still resolve the positive and exclusion cases against approved source-backed rules.

For Gazetteers, reconcile the packaged IDs with the source ledger and verify earlier sources against the frozen baseline. Confirm a regional analogue’s edition, rarity, and price unit. Use Dendan Oil as a case where the apparent name-based category differs from the source’s actual use.


For Armory/Crafttable interoperability samples, use `scripts/sample_armory_crafttable_interop.py` to include every mapped identity before stratifying remaining IDs by source/type. Preserve original and final APK hashes and the selected inventory. Run `apps/arms-and-equipment/tests/crafttable_interop_android.py` only on disposable emulator-5584: it clears QA fixtures and exercises real native bridges/intents for all mappings, safe negatives, replay and restart. It does not prove button/confirmation interaction; keep representative native-UI checks separate. Pass the sample as an imported-ID batch to check_all_records for complete wide/compact card captures.

Check effective prices through engine.price and actual shop quotes: source_value_cp takes precedence over fallback price_cp. Raw fallback differences alone are not price conflicts. Preserve source-game purchase/sell conventions separately from universal guide quotes. Require common BG3 recipe knowledge/out-of-combat/DM approval and physical-material gates in every consuming app. Use one versioned authored clarification layer for shared source-backed notes and summary corrections without mutating frozen source records. Check Copy/PDF description closures as well as visible cards.

Reject unsupported exchanges before ownership changes and hide unsupported owned-quantity affordances. Stress bursts of persisted transfer notifications as well as individual receipts: coalesce rendering without dropping native inbox entries, honor the latest item-inspection request, and prove both ledgers survive process death. A thousand screened/rendered records are not a claim that a thousand distinct source pages were freshly reconciled or that all thousand are craftable.

For shared-library or cross-app changes, read `docs/shared-content/regression-lessons.md` in the HomeBrewDnDApps workspace. It records the demonstrated semantic, projection, old-save and recovery failures and the corresponding reusable test tools. Check final packaged bytes in both apps; distinguish supported mappings from the full searchable catalog.
