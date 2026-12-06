# Path to a Super Kahn’s game app

Status: integration contract and migration requirements, reviewed for Crafttable 0.2.0. The apps remain independently installable and testable. This document distinguishes existing behavior from work required before consolidation.

## Existing boundaries

| Data | Current owner / format | Merge treatment |
| --- | --- | --- |
| Canonical item definitions | Versioned shared Armory catalog, stable catalog item IDs | One immutable catalog authority; bundling its same version in two offline APKs does not create two ownership authorities |
| Recipe/process/shop definitions | `catalog/crafting/crafting.json`, schema/content versions | Shared versioned content module; preserve exact ruleset, sources, adaptations and appraisals |
| Crafttable inventory, purse, plans, projects, ledger | Crafttable private workshop, `schema_version: 2` | Import as its own explicitly assigned owner; do not merge with the Armory bag by name |
| Armory owned bag | Armory private `workshop-bag-v1` preference; current JSON has inventory/accepted/sent/history but no embedded version | Treat current unversioned JSON as the documented `armory-workshop-bag-v1` format; add an embedded format discriminator before exporting for suite migration |
| Transfer transport | Version 1 `kahns-item-transfer` envelope and durable inbox/ack receipts | Keep business ownership and receipt identity separate from Android delivery |
| Item inspection | Stable catalog ID, offline mapped details and companion intent | One shared inspector can replace the intent adapter later |

## Identity and ownership requirements

All future mutable exports must include an origin application, export/schema version, stable installation/workshop ID and export ID. Introduce these additively, with an explicit migration for existing single-workshop saves. Before suite import, assign an explicit character/campaign/inventory owner or retain a distinct imported owner awaiting user assignment. Two copies of the same app on different devices must not receive the same owner merely because they share a package name.

Keep canonical definitions separate from owned instances and quantities. Recipe IDs such as `recipe:brew-healing` and catalog IDs such as `bg3-wiki:3767` identify definitions; neither identifies a player’s unique enchanted object. Future owned objects need independent instance IDs plus a canonical definition reference and per-instance changes. Class-specific proficiencies must extend across the suite’s classes rather than assume Fighter.

On import, preserve source-app local IDs as aliases to canonical IDs. Import Crafttable and the Armory bag into distinct owners first. Reconcile matching transfer receipt identities without granting the same delivered quantity again. Never add two inventory totals simply because display names match. Re-importing the same export must be idempotent. Back up the source saves and make import a transaction with a reviewable summary.

## Current exchange envelope

Version 1 contains `type: "kahns-item-transfer"`, numeric `version: 1`, unique `id`, `source`, `destination`, `catalog_item_id`, integer `quantity` and `ruleset`. Source/destination are the logical applications `crafttable` and `armory`, and must differ. A receiver verifies the supported catalog identity/ruleset before awarding quantity. Retries keep the same receipt identity; they must not prepare a new debit.

Current UI-generated receipt IDs use ASCII letters/digits with colon, dot, underscore or hyphen. The native adapter constrains them to 8–160 characters. Before exposing third-party imports or another suite app, extract one shared protocol schema and add adapter-parity fixtures for valid IDs, unsupported versions, wrong destinations/rulesets, malformed quantities and unknown items. Some current low-level validators have broader coercion/ID limits than the UI producer; do not treat those as a public interchange promise.

In a unified host, replace intents/inboxes with a transactional ownership service. Preserve historical receipts. If both module views reference the same inventory owner, opening the item in another module is navigation, not a second inventory transfer. Define this explicitly before migrating receipts into one database.

## Versions, units and historical agreements

Treat schema version, content version and transport version as different concepts. New content must not change an active project’s promised output or recorded process. Preserve historical recognized proficiencies even when no current recipe uses them. Future project snapshots should additionally retain original source URLs, adaptations and requirement IDs; current snapshots already retain versions, outputs and procedure text.

All fields ending `_cp`, including `gold_cp`, are integer copper pieces. One gp is 100 cp. The pack’s display currency `gp` does not change those storage units. Inventory quantity uses the item’s declared unit: one raw herb, one bottle or one gp-worth of suitable supplies are different units. A material unit is not a spendable coin and is not silently added to a purse. Merchant quotes, canonical values and crafting material expense remain separate.

Current tool/proficiency persistence uses display labels. Before localization or adding class modules, migrate those labels through an explicit alias table to stable capabilities, for example `tool:smith`, `tool:herbalism-kit` and `skill:arcana`. Retain display labels separately; a spelling change must not revoke eligibility.

## UI and host adapters

Keep recipe planning, checkout, ledger and transfer accounting in the shared pure engine. Keep Android package/version checks in the transport adapter. Define host operations by meaning: inspect a stable item ID, open a recipe with batch/options/return context, review an ownership transfer and display a source. A standalone Android intent and a future in-app route should satisfy the same logical operation.

Across modules, reuse terminology, item cards, source/ruleset labels, quantity/currency formatters, filter patterns, accessible controls and confirmation wording. Preserve context on return: selected item/recipe, batch count, filters, scroll and owner scope. A future shared UI library should replace duplication incrementally; merging the databases does not require rewriting the complete UI first.

## Required compatibility fixtures before consolidation

- Import two standalone stores with different owners; quantities and purses remain separate, and replaying either export adds nothing.
- Reconcile a delivered transfer found in both sender and receiver histories; never mint an additional item.
- Rename a tool’s display label while keeping its capability ID; project eligibility remains unchanged.
- Change/remove a recipe after work starts; original outputs and procedure still complete, and historical proficiencies survive.
- Import 100 cp as 1 gp; import one material unit as one material unit, without changing the purse.
- Run valid, invalid-version, wrong-route, wrong-ruleset and duplicate-receipt fixtures against both transport adapters.
- Route the same item/recipe through an Android host and a fake unified host; stable identity, owner, batches and return context remain equivalent.

Deferred decisions: character/campaign schema, unique owned-item instances, common database engine, campaign calendar, synchronized multiplayer ownership and custom content distribution. These are design gates for those features, not blockers for the current standalone release.

## Regional merchant implementation in Crafttable 0.3.0

`catalog/merchants/directory.json` is now the shared versioned identity/location directory, with setting, region, nullable settlement and app-specific shop mappings. Both Android builds embed identical directory bytes. Crafttable uses it for hierarchical location filters and defaults; Armory uses it to label existing merchant businesses. Stock, pricing and ownership remain explicitly separate adapters. Nine Crafttable shops map into ten canonical merchants, five of which also map to existing Armory businesses; Bildrath is Armory-only. These contracts support a future Shopping app without claiming that one exists today.

Regional location defaults are private UI preferences, separate from the financial workshop export. Invalid or removed location IDs recover visibly to All locations. Changing the browse context never erases basket lines. The checkout guard requires the chosen area to include every basket merchant. The runtime companion version gate advances with the expanded item support so the sender rejects an incompatible installed receiver before committing a debit.
