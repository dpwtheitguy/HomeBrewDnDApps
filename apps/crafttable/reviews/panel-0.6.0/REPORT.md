# Crafttable 0.6.0 — armor customization

**Approved within reviewed scope:** fourteen core personalities plus the Legacy Converter; fourteen feature families, 196 core dispositions.

## Use it

1. Open **My supplies** and record or craft one compatible owned armor piece.
2. Choose **Customize one armor**, give it a name and notes, and confirm. One interchangeable suit becomes one individually tracked suit.
3. On that armor, choose **Add armor spikes**. Review the rules, confirm Smith’s Tools access/proficiency and DM approval, and supply **25 gp of smithing materials**.
4. Start installation, then log **16 work hours** in Projects. The same suit returns with one installed modification, **+3 lb** and an estimated **+50 gp guide value**.

Supported bases include 25 ordinary/+1 tabletop suit profiles and samurai lamellar. Existing magical AC, base identity, name and notes remain intact. Shields and non-armor items are excluded.

## Rules

- **Spike Attack:** armor training required; Simple Melee weapon, reach 5 ft, normal Attack-action attack, 1d4 + Strength Piercing damage. No free extra attack, Light, Finesse or mastery.
- **Grappling Spikes:** optional flat 1d4 Piercing once on your own turn when an Attack-action Unarmed Strike establishes a new grapple. No ongoing/contact/incoming-grapple damage, critical hit or damage-bonus inheritance. Normal 2024 grapple requirements still apply.
- Armor AC bonuses do not become spike attack bonuses. Full limits, source links and homebrew provenance remain attached to the owned item.

## Acceptance

| Personality | Final verdict | Original report |
| --- | --- | --- |
| BG3 Tabletop Enthusiast | Passed within documented scope | [Report](rules/bg3-tabletop-enthusiast.json) |
| DM | Passed within documented scope | [Report](rules/dm.json) |
| D&D 2024 Purist | Passed within documented scope | [Report](rules/dnd2024-purist.json) |
| Player | Passed within documented scope | [Report](rules/player.json) |
| Rules Lawyer | Passed within documented scope | [Report](rules/rules-lawyer.json) |
| Campaign Tinkerer | Passed within documented scope | [Report](integrity/campaign-tinkerer.json) |
| Database Admin | Passed within documented scope | [Report](integrity/database-admin.json) |
| Exploit Hunter | Passed within documented scope | [Report](integrity/exploit-hunter.json) |
| Quartermaster | Passed within documented scope | [Report](integrity/quartermaster.json) |
| Kahn’s Suite Architect | Passed within documented scope | [Report](integrity/suite-architect.json) |
| Apprentice Crafter | Passed within documented scope | [Report](experience/apprentice-crafter.json) |
| Device & Platform Reviewer | Passed within documented scope | [Report](experience/device-platform.json) |
| Distracted Player | Passed within documented scope | [Report](experience/distracted-player.json) |
| Visual Presentation | Passed within documented scope | [Report](experience/visual-presentation.json) |
| Legacy Converter | Passed within documented scope | [Report](rules/legacy-converter.json) |

[Machine-validated panel manifest](summary.json) binds final reviewer verdicts to the exact built APKs. Original observations and final rechecks remain separate.

Actual Android checks covered real confirmations/cancellations, installing onto a +1 suit, preserving name/notes, half-work interruption, completion exactly once, pending/completed backup restore, malformed-save rejection, native schema guards, safe undo, protected/reserved materials, keyboard/focus, compact/enlarged layouts and ordinary-stack native transfers without changing the customized instance.

Migration used the actual 0.5.0 APK with inventory, purse, active projects, plans, history and receipts. Format 3 persists once, with a byte-stable second passive launch. Installation terms and all source URLs survive changes/removal of the source definition. A 50-customized-suit stress fixture stayed below the native 2 MB budget; unlimited growth is not claimed.

## Onboarding improvements

Added an explicit armor-customization review family, v3 native array validation, owned-instance conservation tests, old-history migration fixtures, snapshotted modification source links, duplicate and unsafe-transfer guards, and standalone wearing/training/flat-damage wording. Skills, reviewer profiles and repeatable engine/content/Android tests carry these checks forward.

Customized armor remains inside Crafttable; ordinary stacks still transfer. Removal/salvage and arbitrary modification editing are outside this release. Physical SM-T290, API23 runtime, TalkBack and iOS were not tested. The connected physical tablet was not modified.
