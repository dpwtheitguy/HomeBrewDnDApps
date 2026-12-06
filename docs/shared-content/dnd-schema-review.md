# D&D shared-content semantic review

Review personality: **D&D Schema Expert**. This document separates requirements for the current shared-database refactor from future schema extension points. It does not certify that all D&D content, classes, effects or crafting processes have been implemented.

The initial source audit covered 3,352 Armory definitions, 156 Crafttable definitions, 144 exact catalog mappings, 135 recipes/processes and 11 shops. Every current mapping and explicit recipe item reference resolves; no duplicate mapping was found. This establishes reference consistency, not complete gameplay/source fidelity.

## Current architectural contract

Both applications should use byte-identical immutable content databases and the same versioned content-access contract. Their views may differ, but item identity, source-backed rules, unit, effective value and recipe prerequisites must not differ merely because one screen belongs to a different app.

Keep immutable definitions apart from player-owned state. Character inventory, custom items, labels, notes, remaining charges, installed modifications, purse, plans, pending projects and accepted/sent receipts remain in player saves. An item definition is not an owned object; a family is not a concrete variant; an owned instance is not an interchangeable stack.

A catalog update must never silently reassign an existing ID to a different unit, ruleset, physical base or ownership meaning. Addition of content is straightforward; removal or semantic reassignment requires an explicit migration and compatibility decision. Raw source text, verified transcriptions, authored adaptations and display clarifications must remain separately identifiable.

## Entity and identity model

| Concept | Required distinction |
|---|---|
| Definition | Stable namespaced identity, source dataset, source revision and target ruleset |
| Variant | Parent definition plus concrete subtype, rarity and actual mechanical profile |
| Owned instance | Unique player-owned identity referring to a definition/variant revision, with personal state |
| Stack | Quantity of interchangeable units of one exact definition/variant; no hidden personalization |
| Family reference | Browsable umbrella description; may require a variant before use or pricing |
| Reskin | Explicit published base reference and authored cosmetic changes; no implied extra powers |
| Conversion | Original edition/profile plus separately reviewed modern profile and change rationale |
| Recipe | Stable versioned process transforming specific inputs into declared outputs under explicit policy |
| Effect | Versioned rule component with a source basis, not an inferred power from an item's name |

Names are presentation fields and aliases are explicit relationships. Do not map a cultural scimitar to a mundane Scimitar because the strings look similar. Do not merge a source-specific enchanted katana with a mundane reskin or a quest eyepatch with an ordinary accessory. Preserve family and concrete-variant identifiers separately. IDs intended for transport should avoid punctuation forbidden by the transport contract, such as `#`.

Class, species, culture, campaign and resource identities must be extensible namespaced rows, rather than a fixed enum of fourteen classes. A future class from another edition or a homebrew Ninja must not overwrite a 2024 class definition merely because its display name matches. Separate ownership, wearing/holding permission, training penalties, attunement qualifications and actual feature grants.

## Ruleset and source fidelity

Store a ruleset/profile key, source revision, locators and exact preserved text independently of parsed mechanics. BG3 game behavior, BG3 Honour-mode exceptions, official tabletop rules, legacy source facts, modern adaptations and campaign house rules need distinct profile scopes.

A target-ruleset conversion does not erase its legacy origin. Edition filters should deliberately specify whether they refer to the source edition or playable profile. A native BG3 recipe is not automatically an official D&D2024 crafting recipe. The application should expose clear human explanations such as “Tabletop adaptation” or “Guide estimate”; raw importer statuses should not become player-facing rules.

Preserve UTF-8 transcription bytes and their hashes. MD5 can compare preserved text but is not an authenticity/security signature. A content pack SHA-256 detects corruption only when checked against an expected trusted manifest; a self-supplied digest alone does not establish who authored the package.

Each normalized field should be traceable to a source or an explicit adaptation. Absence of an optional field is not proof that a property is forbidden or absent. For example, unknown attunement is different from no attunement, and unknown duration is different from instantaneous.

## Gameplay model extension points

These are semantic requirements for future structured profiles, not claims of new runtime capabilities. Preserve complete source text while migrating individual verified mechanics into typed structures.

| Area | Fields and boundaries |
|---|---|
| Activation | Action type, bonus/reaction trigger, replacement versus additional attack, outside-combat restriction, casting versus item-use action |
| Attack | Weapon/unarmed/spell distinction, ability choice, proficiency/training, enchantment, attack bonus, hit versus on-hit rider |
| Damage/healing | Dice/formula, ability modifiers, damage type, fixed versus rolled amount, conditional riders, critical behavior and target exceptions |
| Targets | Number and choice, creature/object types, sizes/anatomy, willing/hostile/self, line of sight and valid anchors |
| Distance/area | Numeric amount, source unit, canonical unit, shape and origin; range is distinct from radius/diameter and weapon reach |
| Duration | Explicit unit, instantaneous/permanent/concentration, start/end-of-turn timing, termination and repeat-save timing |
| Saves/checks | Ability, DC formula or fixed DC, success/failure/partial outcomes, repeat conditions, implementation exceptions |
| Resources | Uses, charges, separate pools, expenditure, recharge timing/dice, destruction risk and limited per-day/turn triggers |
| Conditions | Conditions granted/applied, prerequisite states, immunity/resistance/vulnerability, removal and prevention clauses |
| Equipment | Damage/AC/weight profile, handedness, reach/range, ammunition/loading, mastery, special properties and relevant training |
| Identity/inheritance | Base profile, overridden fields, additional effects and exact stacking policy; armor AC bonuses are not weapon attack bonuses |
| Attunement/access | Required qualification, item slots/anatomy, wearing/holding requirements and source-specific exceptions |
| Spell grants | Exact spell/profile reference, spell level, upcasting, DC/attack source, components, concentration, charge costs and casting frequency |

A structured effect may be compound and conditional. A single `damage` string or generic `special_power` flag is insufficient for an item with a triggered grapple rider and a separate weapon attack. Do not turn every profile into a combat engine during this refactor. Mark supported capabilities explicitly and retain faithful human-readable rules for unsupported automation.

Magic status and rarity must be independent. Recommended states are `magic_status = magical | nonmagical | unknown` and `rarity_mode = single | varies | unknown | not_applicable`. A null rarity must never automatically mean mundane. Rarity is scoped to a particular variant and rules profile.

## Quantities, prices and value decisions

Use exact integer copper for the current universal guide policy and explicit numeric/source units for other currencies. Preserve legacy ducats and their appraised GP conversion separately, with basis and uncertainty. A source quantity of zero or a missing value is not automatically free.

An effective value decision should include status, amount/unit, basis, source/profile revision and any range. Distinguish published value, rarity-based guide estimate, campaign appraisal, variant range, priceless/DM-only, unavailable and genuinely free. Source-listed buy/sell history is not the same as the app's universal guide quote. Compare `source_value_cp` before fallback `price_cp` under the current contract; six dormant fallback differences previously produced false positives.

Consumable valuation is distinct from crafting cost/time. Spell Scroll is an explicit exception to generic consumable halves; spell level, spell identity and scribing requirements need their own profile. Do not use a universal “potion = 50 gp” fallback for a variable-rarity family.

A family has no scalar usable price until a subtype is chosen when the source gives different values/rarities. A minimum/maximum may support an explicitly labeled range. Search/budget filters, sort order, cards, copy/export and shops must agree on that meaning. Fixing only a visible table leaves shop quotes and price filters inconsistent.

The current textual supply units include authored conventions, including the campaign's 50-ft Rope unit. Preserve such conventions. A recipe unit representing 1 gp of suitable materials is not necessarily a physical object weighing 1 lb; quantity kind and unit must be explicit. Unknown weights remain unknown rather than fabricated.

## Crafting and economy relationships

Normalize recipes, inputs, alternatives, outputs, processes, prerequisites and steps with explicit ruleset and unit. Each component should distinguish consumed input, reusable tool/catalyst, physical base, output, byproduct and recoverable material when the source actually makes those distinctions. Do not add unsupported mechanics merely to fill columns.

A wildcard input needs a declared family/tag, ruleset boundary and candidate options. A BG3 healing potion cannot satisfy tabletop herbal-material requirements simply because both mention healing. Tool proficiency and tool access are separate semantic requirements even where today's checklist records them together. Crafting an armor modification does not grant armor training.

Record known-recipe, outside-combat, physical-material and DM-approval conditions wherever they apply. Shared descriptive Armory panels must retain the same requirements as Crafttable's actionable dialog. A cultural reskin, launchable grappling assembly and magical enchantment have different process assumptions and physical components.

Project agreements should snapshot recipe version, selected alternatives, actual inputs, outputs, time, price basis, effects and sources at commitment. Content corrections may improve future recipes but must not silently rewrite paid active work. Starting and completing work must conserve actual ownership and award each output only once.

Shop templates should refer to canonical definitions/variants, region/setting/culture, eligibility, stable stock, daily rotation policy and stock limits. The app's date supplies the deterministic daily seed; item prices stay under the shared universal policy. A shop's wealth is not a universal item price multiplier. Campaign-specific historical pricing can be preserved as source context without becoming an undisclosed active markup.

## Safe updates and interoperability

Keep schema version, content version, app/engine contract and dataset versions separate. Both apps should compare the same content identity and use one canonical source for shared rules and quantities. Future extensions can use namespaced, schema-versioned documents until a concrete engine consumes them; unknown capabilities must not silently grant effects.

A content activation check must account for definitions referenced by player inventory, protected/reserved stacks, customized instances, active/completed agreements and transport receipts. Retain old content for rollback. Save migration must preserve personal IDs, notes, charge state, class choices, history and ownership. Installing the same content must be idempotent.

A full database hash establishes freshness but is not the entire quantity-compatibility rule. Pending receipts can outlive an update. Validate at least stable item identity, ruleset and unit, and explicitly handle old supported receipt versions rather than permanently stranding a previously paid transfer. Receipt replays remain exactly-once despite content refresh or process death.

## Confirmed Giant Strength findings and bounded proposal

`open5e-srd-2024:srd-2024_potion-of-giant-strength` is a family reference with five source-table rows representing six giant types. The frozen normalized record currently has `magic:false`, a `mundane` tag and null rarity, while the official item is a magical potion with variable rarity. Its old category appraisal also supplies one value across several rarities.

The source-backed proposal fixture is `outputs/shared-db-2026-11-28/schema/giant-strength-variant-contract.json`. Root subsequently authorized the bounded canonical overlay `shared/content/item-variants.json`, which declares six child identities, source references, independent magic/rarity status and guide-estimate values. Final package inclusion still requires validation. The parent requires a variant and has no active scalar transaction quote.

| Variant | Strength | Rarity | Rarity-based consumable guide estimate |
|---|---:|---|---:|
| Hill | 21 | Uncommon | 200 gp |
| Frost | 23 | Rare | 2,000 gp |
| Stone | 23 | Rare | 2,000 gp |
| Fire | 25 | Rare | 2,000 gp |
| Cloud | 27 | Very Rare | 20,000 gp |
| Storm | 29 | Legendary | 100,000 gp |

These are derived guide estimates, not guaranteed shop prices or crafting costs. Preserve the original family/source record and link it to the verified child profiles. Do not automatically onboard crafting recipes or transfer mappings for these children.

The type/score/rarity combinations were checked against the [official Potion of Giant Strength entry](https://www.dndbeyond.com/sources/dnd/br-2024/magic-items-a-z#PotionofGiantStrength). Value estimates derive from the [official rarity-value guidance](https://www.dndbeyond.com/sources/dnd/br-2024/magic-items#MagicItemRarity), including the consumable adjustment. Sources were reopened on 2026-11-28.

## Acceptance checks for the current refactor

1. Extract both final APK databases and require identical bytes and expected manifest digest.
2. Verify all current item IDs, source documents, exact text hashes, supplements, 144 mappings, 135 recipes/processes and 11 shops against the input ledger.
3. Require foreign-key integrity and ruleset/unit consistency; deliberately reject duplicate mappings and broken references.
4. Verify source-first effective prices and explicit family/variant statuses, rather than comparing unrelated raw fallback fields.
5. Exercise both apps' actual DB-backed document and item endpoints, including matching source-backed clarifications and recipe prerequisites.
6. Validate invalid, incompatible, removed-reference and repeated content updates without changing player saves or active agreements.
7. Test supported and unsupported transfers, old/pending receipts, replay, interruption and both directions on the final APK pair.
8. Screen all rendered card states in wide and compact layouts and inspect representative screenshots manually; this does not replace source reconciliation.
9. Keep source inspection, isolated schema/engine execution, actual Android interaction and future recommendations separately labeled in final reports.

Status: initial semantic review complete; final packaged-schema approval remains pending until the implemented database and both final APKs are available.

## Taxonomy reference discovered during normalization

The frozen source taxonomy has a Karameikos parent reference to `region:known-world` without defining that row. The canonical repository taxonomy already defines the Known World, its alias and Mystara parent. Resolve only this referenced missing row from the existing canonical registry, recording provenance and the registry hash; preserve the original frozen document and avoid importing unrelated unshipped taxonomy. This is a reference repair, not an invented cultural attribution.

## Semantic validation additions from isolated mutation review

Foreign-key integrity alone accepted a variant whose ruleset differed from its parent. The focused builder validator now reconciles normalized rows with canonical documents: item mappings/units/source-first values, variant profiles/prices/ranges, recipe components, prerequisites/physical gates, process duration, source references, merchants/locations, taxonomy and offline-card identities. Eighteen independent mutation/positive tests and the original nine builder tests passed.

The universal guide policy now also controls both price and buy budget indices. Legacy buy/sell appraisal metadata is preserved separately; it is not the live shop/budget quote. A stale pre-refactor master database is intentionally rejected until rebuilt. Final native/database-package and Android approval remain separate.

## Final packaged-schema recheck

The final review binds Armory0.5.0/code396 and Crafttable0.7.0/code11 to content version `1.2e5c08851c276dd162dea004`, database SHA-256 `a3fd26ced895e9f955cc70663e4ee89d8b4e9509af61dd8bb114cdcc10c13de7`. Both actual APKs embed identical database bytes and matching manifests, without independent loose JSON copies. Thirty-nine shared-content tests passed, including nineteen independent semantic tests.

A final normalization check found that source-declared `varies` had been treated as a single rarity whenever the source string was truthy. This was corrected case-insensitively. Horn of Valhalla, Ioun Stone, Potions of Healing and Spell Scroll preserve their source variable-rarity classification; the authored Giant Strength family also remains variable. Prepared card labels/indexes agree, without adding variants or changing the other families' quote policies.

The final schema personality verdict is passed with limits. Root's native/Android/user-save/transfer/card regressions are separate evidence, and future class/effect domains remain declared extension seams rather than populated gameplay engines. The exact approval and evidence hashes are in `apps/arms-and-equipment/reviews/shared-db-2026-11-28/schema/final-recheck.json`.
