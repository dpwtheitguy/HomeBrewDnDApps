# Fresh full-personality regression — 2026-12-05

All 22 active perspectives passed with documented scope limits. Armory 0.5.1 fixes the shared armor-use guidance gap; Crafttable remains 0.7.0. The same versioned reference database remains in both APKs.

| Personality | Verdict |
|---|---|
| [Builder_Custom](builders/custom/initial-review.json) | Pass with limits |
| [Builder_minmax](builders/minmax/initial-review.json) | Pass with limits |
| [Apprentice Crafter](experience/apprentice-crafter.json) | Pass with limits |
| [Device & Platform Reviewer](experience/device-platform.json) | Pass with limits |
| [Distracted Player](experience/distracted-player.json) | Pass with limits |
| [Visual Presentation](experience/visual-presentation.json) | Pass with limits |
| [Campaign Tinkerer](integrity/campaign-tinkerer.json) | Pass with limits |
| [Database Admin](integrity/database-admin.json) | Pass with limits |
| [Exploit Hunter](integrity/exploit-hunter.json) | Pass with limits |
| [Quartermaster](integrity/quartermaster.json) | Pass with limits |
| [Kahn’s Suite Architect](integrity/suite-architect.json) | Pass with limits |
| [BG3 Tabletop Enthusiast](rules/bg3-tabletop-enthusiast.json) | Pass with limits |
| [DM](rules/dm.json) | Pass with limits |
| [D&D 2024 Purist](rules/dnd2024-purist.json) | Pass with limits |
| [Player](rules/player.json) | Pass with limits |
| [Rules Lawyer](rules/rules-lawyer.json) | Pass with limits |
| [Legacy Converter](rules/legacy-converter.json) | Pass with limits |
| [Armory Combat Reviewer](supplemental/armory-combat-reviewer.json) | Pass with limits |
| [Database Architect](supplemental/database-architect.json) | Pass with limits |
| [DBA Admin](supplemental/database-admin.json) | Pass with limits |
| [DBA Developer](supplemental/database-developer.json) | Pass with limits |
| [D&D Schema Expert](supplemental/dnd-schema-expert.json) | Pass with limits |

| Final-build check | Coverage | Result |
|---|---:|---|
| Host regression suites | 21 | Pass |
| Android regression suites | 11 | Pass |
| crafttable native update/recovery checks | 54 | Pass |
| armory native update/recovery checks | 54 | Pass |
| All catalog identities: 144 bidirectional mappings and 3208 safe negatives | 3352 | Pass |
| Android filter/sort/price compositions | 311 | Pass |
| Actual crafting and return journeys | 2 | Pass |
| wide visual DOM/rules check | 3352 | Pass |
| wide bg3 DOM/rules check | 2192 | Pass |
| wide conversions DOM/rules check | 186 | Pass |
| wide bound native screenshots | 16 | Pass |
| compact visual DOM/rules check | 3352 | Pass |
| compact bg3 DOM/rules check | 2192 | Pass |
| compact conversions DOM/rules check | 186 | Pass |
| compact bound native screenshots | 16 | Pass |
| Actual armor cards and native Copy controls | 7 | Pass |
| Actual Plate PDF export including rules and notes | 1 | Pass |
| Recorded review validates without local build cache | 1 | Pass |

## Findings fixed

- RERUN-COMBAT-ARMOR-CONTEXT: Armory now reuses the shared armor-use guidance, effective Strength exception and ordinary/specific handling scope. Renderer, seven native cards/Copy, PDF and full viewport scans verify it.
- DBADEV-QA-PORTABILITY-001: Authored51-case generators and cache verifier are tracked; released-input sparse-checkout reproduction and actual108 native checks passed.
- DBA-DEC05-PUBLISH-001: Published certificates now bind current APK/report hashes; historical certificate archived and independently reconciled.
- DBA-DEC05-PUBLISH-002: Metadata preflight rejects malformed/nonobject/mistyped certificates before release changes; nine isolated controls are now a repeatable host suite.

## Limits

- Headless Android10/API29; physical SM-T290, API23 runtime, TalkBack and iOS remain unverified.
- Source comparisons are scoped in each role. Full 3,352-record capture and structural reconciliation do not certify every original source page.
- 16 core reviewers have240 feature dispositions; Legacy Converter, Combat and four database specialists have separate named scopes. Several lenses were grouped within agents, with methods disclosed.
- The current 135 recipes/144 transfer mappings do not make every 3,352 catalog item craftable. Owned/customized armor cannot be flattened into ordinary item transfers.
- The arbitrary research composer is a prototype. Future 14-app discovery/character/effect integration and retirement of custom saved requirement names need additional work.
- PDF source tables/status wording retain known presentation limitations; source appraisals outside explicitly modeled variants were not comprehensively repriced.
- Detailed runtime captures are generated locally. Committed reviewer reports bind exact artifacts, and repository fixture scripts document reproducible native execution.

The original frozen Armory beta/source archive remains unchanged. Exact report/artifact fingerprints and initial-versus-final observations are recorded in all-personalities.json and individual reports.
