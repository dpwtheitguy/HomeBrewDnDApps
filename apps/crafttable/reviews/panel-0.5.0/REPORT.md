# Crafttable 0.5.0 — special gear review

**Approved for reviewed scope:** fourteen core personalities plus the Legacy Converter. All thirteen feature families were reviewed; original reports and final APK rechecks remain separate.

| Craftable item | Implemented profile | Crafting |
| --- | --- | --- |
| Eyepatch | Ordinary leather eye patch; no magic or AC bonus | Leatherworker’s Tools, suitable physical materials,8 hours |
| Samurai Armor (Lamellar) | Declared Scale Mail reskin:AC 14 + Dex (max +2),medium training,Stealth Disadvantage,45 lb | Smith’s Tools,25 gp materials,40 hours |
| Katana | Declared Longsword reskin:1d8 Slashing,Versatile (1d10),Sap,3 lb | Smith’s Tools,7 gp materials,16 hours |
| Crossbow Grappling Launcher | Homebrew object-anchor rig with load/launch actions,50 ft maximum,DC 13 Dexterity (Acrobatics),normal climbing and recovery | Real Light Crossbow + Grappling Hook + Rope + 10 gpmechanical materials;Tinker’s Tools;64 hours assembly |
| Boomerang | Declared adaptation:1d4 Bludgeoning, Dexterity, Thrown 60/120 ft; no automatic return or assigned mastery | Woodcarver’s Tools,1 gp materials,8 hours |

Grappling Hook and Rope also have standalone recipes. Preparing the launcher’s components from raw materials increases its total planned work to104 hours and collects all prerequisite tool requirements. The50-ft Rope unit is explicitly a campaign convention; its published 2024 cost/weight are preserved.

The new Wayfarer’s Workshop in Thyatis City supplies these designs and materials. It is an original campaign merchant, with universal guide pricing and the existing regional/date stock system.

The five local designs have complete source-linked offline cards. They are not mapped for Armory transfer yet; the canonical Hook/Rope are mapped. Actual native Hook transfer was tested. The eyepatch’s hypothetical danger-detection enchantment and automatic-return boomerangs are outside this ordinary-item batch.

## Personality evidence

| Reviewer | Verdict | Original report |
| --- | --- | --- |
| BG3 Tabletop Enthusiast | Passed within scope | [Report](rules/bg3-tabletop-enthusiast.json) |
| DM | Passed within scope | [Report](rules/dm.json) |
| D&D 2024 Purist | Passed within scope | [Report](rules/dnd2024-purist.json) |
| Player | Passed within scope | [Report](rules/player.json) |
| Rules Lawyer | Passed within scope | [Report](rules/rules-lawyer.json) |
| Campaign Tinkerer | Passed within scope | [Report](integrity/campaign-tinkerer.json) |
| Database Admin | Passed within scope | [Report](integrity/database-admin.json) |
| Exploit Hunter | Passed within scope | [Report](integrity/exploit-hunter.json) |
| Quartermaster | Passed within scope | [Report](integrity/quartermaster.json) |
| Kahn’s Suite Architect | Passed within scope | [Report](integrity/suite-architect.json) |
| Apprentice Crafter | Passed within scope | [Report](experience/apprentice-crafter.json) |
| Device & Platform Reviewer | Passed within scope | [Report](experience/device-platform.json) |
| Distracted Player | Passed within scope | [Report](experience/distracted-player.json) |
| Visual Presentation | Passed within scope | [Report](experience/visual-presentation.json) |
| Legacy Converter | Passed within scope | [Report](rules/legacy-converter.json) |

[Machine-validated panel manifest](summary.json) includes actual reviewer verdict pointers and current APK/content fingerprints. The release gate requires the supplemental Legacy Converter review for this converted batch.

## Validation and lessons

All 135 recipes passed positive and rejection cases. Isolated probes cover 217 dated merchant offers, 144 mapped transfers, all five unsupported local transfers, protected components, competing plans and saved agreements. Actual API29 Android UAT covered all current feature families, all seven new recipes, compact/enlarged layouts, updates and native transfers.

The source reviewer corrected a 50-ft Rope provenance assumption. Onboarding now explicitly separates published facts from campaign units, cultural reskins and legacy adaptations. New regressions enforce complete inline definitions, immutable unsupported-transfer rejection, exact component consumption and current icon credits. Evidence-gate tests use isolated fixtures and reject old reviewer approvals rebound to a new APK.

Physical SM-T290, API23 runtime, TalkBack and iOS remain unverified. Android measurements used API29/WebView74; no low-endhardware performance guarantee is implied.
