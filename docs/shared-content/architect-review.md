# Database Architect review — shared content foundation

The builder now produces one deterministic `kahns-content.db`, one outer integrity manifest, and one installable ZIP. Both applications must package and serve the exact same database bytes. App-specific builds must not independently prepare search indexes or regenerate item cards.

## Concrete implementation

- `scripts/build_shared_content.py` verifies every file listed by the frozen source archive, copies its SQLite database, prepares the existing Android FTS4/card/price/proficiency projections once, then adds shared tables and documents.
- `shared/content/schema.sql` retains current item IDs/tables and normalizes crafting definitions, mappings, processes, recipe components/requirements, merchant locations, sources/references, taxonomy, effective values, explicitly declared variants, assets and extension-domain boundaries.
- Both legacy JSON aliases for the crafting pack are exact copies of the same document. Source supplements, crafted item cards, shared clarifications, taxonomy, merchant directory, credits and SVG type icons are served from `content_documents(path,payload,sha256)`.
- `--if-current` reuses an artifact only when every input fingerprint, actual database byte hash/length, integrity/FK/document checks, and both ZIP members agree. Corrupt or stale artifacts rebuild. Output paths and wall-clock times do not affect the bytes.
- The outer `content-manifest.json` contains schema1, engine contract1, input-derived content version, database SHA256/bytes, document hashes and dataset/count metadata. SQLite `PRAGMA user_version=1` is the native compatibility boundary.

## Hash and source boundaries

A database cannot contain its own final byte digest. The outer manifest is authoritative for the actual shared DB bytes. The DB's legacy `manifest.json` is explicitly source-catalog metadata with the upstream DB digest and prepared-base digest; its original source file list is not a claim to hash the augmented shared database. `source-catalog-manifest.json` preserves the original archive metadata. Existing source JSON/transcriptions and original item/price/tag records remain intact.

The source ZIP omitted the `region:known-world` parent while child entities referenced it. The exact missing parent already existed in the repository's canonical taxonomy. The builder resolves only that parent closure from that explicit record, fingerprints its source and records the derivation. `source-taxonomy.json` preserves the frozen source. Unresolved references have an explicit registry with `definition_available=0`, so future source debt cannot be disguised with invented labels. Current unresolved count is zero.

## Prices, units and variants

Crafting source_value_cp takes precedence over fallback appraisal_value_cp, and mapped values are checked against the canonical source guide reference. Recipes retain explicit ruleset, unit, quantity and source per component. Units are validated against the declared contract; wildcard components with ambiguous units reject. Unmapped catalog records use `source-defined` units rather than pretending source bundles are single ammunition pieces.

Giant Strength has six explicitly authored variant definitions. The parent has quote_status `requires_variant`, scalar value NULL and a documented guide-value range. Its raw50gp source appraisal is preserved, while search price columns are NULL. The `effective_tags` view adds magical classification and removes the false mundane effective tag without rewriting source tags. Native and UI consumers must honor those contracts; the builder alone is not final runtime approval. The family is not silently mapped to Crafttable or counted as six new canonical catalog entries.

## Future D&D scope

Stable definitions, concrete variants, authored adaptations and owned instances are distinct identities. Character/class/species/background/feat, detailed effect/action/resource semantics and future spell schemas are declared extension seams, not fabricated supported data. Source-specific mechanics remain losslessly in canonical JSON until an explicitly versioned semantic migration is reviewed. Existing proficiency projection is retained without asserting all future character class rules have been implemented.

No player inventories, custom items, notes, plans, receipts, projects or instances are in the content DB. Updating content must never replace app-owned mutable saves. Started projects retain their own agreed snapshots. Installer compatibility must preserve existing identities, units and ruleset mappings before accepting additive content changes.

## Validation and native requirements

Nine behavioral tests cover deterministic DB/ZIP rebuilding, verified cache/corruption repair, source/document alias preservation, exact approved149-card parity, source-first values and explicit Rope units, variant-aware classification/value preservation, no user-state tables, invalid mappings/components/units/rulesets and FK/document corruption. These are implemented in `tests/test_shared_content_builder.py` and pass.

The current database contains3352 canonical items,156 crafting items,144 mappings,135 recipes/processes,11 shops,12 merchants,149 offline cards, six variants and72 DB-backed documents. It is about45MB uncompressed and remains read-only/paged; app/APK and cold-install performance still require runtime measurement. The largest existing JSON document is about1.77MB UTF8. Native document access should use bounded SQLite substr reads to avoid CursorWindow limits as source coverage grows. JSON/SVG payload hashes establish integrity, not publisher authenticity; release provenance and an optional future signature policy remain separate.

Verdict: builder/schema foundation passes its isolated implementation scope. Final application approval requires native integration, import/migration/rollback/recovery tests, exact byte parity in both APKs and the root's broad Android regression panel. No physical device or user save was touched by this reviewer.

## Final packaged architecture recheck

The final packaged Crafttable APK (`a6f4ae72bbc5510f792e082b929937eb00d20709f4b6c7ba60fdb7b388274c9f`) and Armory APK (`8202c6b462baebdd266cb5e7f1cb38b4875d945c382bbf46c56320b22395a1d4`) contain byte-identical shared ZIPs and manifests. Extracted SQLite SHA256 is `3a31ffc70da56fbc0697300b68748839740862927d5046ff4685361881532864`, content version `1.591b288b330622862f36a55b`. I independently extracted both packages, checked their inner/outer manifests and hashes, ran the current semantic/projection validator on the extracted DB, and verified no user-state tables were introduced. All nine owned builder tests passed again.

The current validator closes the earlier normalized-versus-document gap: exact crafting item/mapping, recipe/component/requirement, process, shop, modification and value/classification projections are reconciled with canonical documents, in addition to ordinary foreign keys and byte hashes. Runtime authoring semantics are validated separately from structural agreement. Prepared price/range/rarity projections now account for the Giant Strength family; the immutable source record is retained.

I inspected the common read-only repository, same-signature read-only pack provider, explicit import/sync/rollback controller, leased snapshot behavior and shared validator. Root's final native evidence contains54 passed cases and zero failures; I checked the recorded case results rather than treating command completion as test success. I did not operate the emulator in this recheck. Its runtime evidence remains attributed to root; broad application/card regressions remain their own reviewer scope.

**Architecture verdict: passed with explicit limits for the final pair.** Future custom packs may not retire arbitrary saved campaign requirement vocabulary without a corresponding state migration. Current shipped requirements use retained standard vocabulary. This retirement case remains unsupported rather than silently promised safe; the follow-up two-generation fixture is documented in `docs/shared-content/regression-lessons.md`. Future character/spell/effect semantics remain extension seams. Physical SM-T290/API23/TalkBack/iOS validation is still separate. Exact final evidence is `outputs/shared-db-2026-11-28/architect/final-recheck.json`.
