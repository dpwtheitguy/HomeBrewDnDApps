# Crafttable full personality review

**Final build:** Crafttable 0.4.1 (7), companion 0.4.385 (391), content 2026-11-19.2.

All fourteen named lenses completed review of all thirteen current feature families. Three subagents carried the lenses in groups of five, five and four, with separate reports. Initial full reviews used 0.4.0; affected reviewers then verified fixes in the exact final 0.4.1 APK.

Scope: 149 supplies/items, 128 recipes, 51 standard +1 equipment routes, 142 offline item cards, and 10 Crafttable shops. All 182 feature dispositions are recorded in [summary.json](summary.json).

| Personality | Final verdict | Evidence |
| --- | --- | --- |
| Player | Passed within documented scope | [Original review](rules/player.json), [final recheck](rules/patch-recheck.json) |
| DM | Passed within documented scope | [Original review](rules/dm.json), [final recheck](rules/patch-recheck.json) |
| Rules Lawyer | Passed within documented scope | [Original review](rules/rules-lawyer.json), [final recheck](rules/patch-recheck.json) |
| BG3 Tabletop Enthusiast | Passed within documented scope | [Original review](rules/bg3-tabletop-enthusiast.json), [final recheck](rules/patch-recheck.json) |
| D&D 2024 Purist | Passed within documented scope | [Original review](rules/dnd2024-purist.json), [final recheck](rules/patch-recheck.json) |
| Database Admin | Passed within documented scope | [Original review](integrity/database-admin.json), [final recheck](integrity/patch-recheck.json) |
| Exploit Hunter | Passed within documented scope | [Original review](integrity/exploit-hunter.json), [final recheck](integrity/patch-recheck.json) |
| Quartermaster | Passed within documented scope | [Original review](integrity/quartermaster.json), [final recheck](integrity/patch-recheck.json) |
| Campaign Tinkerer | Passed within documented scope | [Original review](integrity/campaign-tinkerer.json), [final recheck](integrity/patch-recheck.json) |
| Kahn’s Suite Architect | Passed within documented scope | [Original review](integrity/suite-architect.json), [final recheck](integrity/patch-recheck.json) |
| Visual Presentation | Passed within documented scope | [Original review](experience/visual-presentation.json), [final recheck](experience/patch-recheck.json) |
| Distracted Player | Passed within documented scope | [Original review](experience/distracted-player.json), [final recheck](experience/patch-recheck.json) |
| Apprentice Crafter | Passed within documented scope | [Original review](experience/apprentice-crafter.json), [final recheck](experience/patch-recheck.json) |
| Device & Platform Reviewer | Passed within documented scope | [Original review](experience/device-platform.json), [final recheck](experience/patch-recheck.json) |

## Findings fixed and rechecked

1. Shield benefits now state the shield-training prerequisite.
2. Firearm enchanting tools are explicitly DM-approved exceptions; ordinary firearm manufacture still uses Tinker’s Tools.
3. All 26 BG3 recipe dialogs share the known-recipe, out-of-combat and tabletop-approval limits.
4. Nonempty and recursive recipes enforce the canonical physical-material confirmation flag.
5. Removing shield/firearm recipes no longer invalidates previously agreed active projects through lost approval identities.
6. Both native and JavaScript companion-version guidance match the actual compatibility floor.
7. Compare shops controls meet the 44px minimum touch target.
8. Sample-herb notices correctly describe BG3 supplies while retaining All browsing mode.
9. Long attribution URLs wrap inside compact screens.

## Evidence and continued improvement

Rules reviewers executed every recipe with allowed inputs and rejected empty starts without mutation. Integrity checks covered all 51 upgrade routes, 200 dated merchant offers and 142 transfer mappings. Android reviewers exercised actual confirmations/cancellations, timed output, plans, shops, protection, keyboard/lifecycle, backups, transfers and upgrade preservation. Final patch acceptance added eleven targeted Android checks.

Onboarding instructions and agent profiles now cover subtype restrictions, source-table exceptions, shared process qualifiers, schema/runtime flag agreement, stable requirement vocabulary, secondary touch targets and expanded credits. Permanent regressions were added for the observed failures.

The new `crafttable-personality-review` skill and `scripts/publish_crafttable_reviewed.py` require all fourteen reports, full feature dispositions, reviewer rechecks, resolved findings and current APK/content fingerprints before publishing tester APKs. The evidence gate has six positive/negative tests. Local debug builds remain available before review.

## Limits

Measured device evidence is Android 10/API29 with WebView 74 on the disposable emulator. Physical SM-T290, API23 runtime, TalkBack and iOS remain unverified. Role reports distinguish source inspection, isolated engine execution and real Android interactions. This is acceptance for reviewed scope, not proof of every possible interaction.

Final tester APKs are published under `builds/`. The visible emulator 5582 was no longer connected when the final deployment was attempted; its workshop was not changed.
