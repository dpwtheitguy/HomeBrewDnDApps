# Shared library regression result

Final test pair: Arms and Equipment 0.5.0 and Crafttable 0.7.0. All four requested database reviewers passed with documented limits; the complete crafting panel also passed.

Both APKs contain identical versioned reference database bytes. Private inventories, notes, custom items and crafting projects remain separate. Updates, trusted local imports, companion sync and compatible rollback are available in About → Shared library.

| Check | Coverage | Result |
|---|---:|---|
| Host regression suites | 18 | Pass |
| Android regression suites | 11 | Pass |
| Crafttable native update/recovery checks | 54 | Pass |
| Armory native update/recovery checks | 54 | Pass |
| Armory private XML parity | 4 | Pass |
| Published APK upgrade snapshot parity | 7 | Pass |
| Actual Android file-picker import | 1 | Pass |
| Visible sync/rollback and mismatch guards | 4 | Pass |
| Unauthorized provider callers denied | 2 | Pass |
| Actual Android filter/sort/price compositions | 311 | Pass |
| All native bidirectional mappings and unsupported identities | 3352 | Pass |
| Actual crafting and Armory return journeys | 2 | Pass |
| armory full packaged record audit | 3352 | Pass |
| crafttable full packaged record audit | 3352 | Pass |
| wide visual rendered card check | 3352 | Pass |
| wide bg3 rendered card check | 2192 | Pass |
| wide conversions rendered card check | 186 | Pass |
| compact visual rendered card check | 3352 | Pass |
| compact bg3 rendered card check | 2192 | Pass |
| compact conversions rendered card check | 186 | Pass |
| Actual native Copy/PDF export | 1 | Pass |
| wide refreshed bound native screenshots | 16 | Pass |
| compact refreshed bound native screenshots | 16 | Pass |
| Dec5 unchanged artifact/source revalidation | 6 | Pass |
| Full final app regression stage completion | 7 | Pass |

Fixed findings include canonical/native projection drift, incorrect price indices, missing family rarity filtering, source variable-rarity normalization, coherent invalid recipe authoring and old owned-armor eligibility changes. Each has an explicit regression or mutation guard. See [lessons](../../../../docs/shared-content/regression-lessons.md).

Limits:
- Headless Android 10/API29; physical SM-T290, API23 runtime, TalkBack and iOS remain unverified.
- Full card DOM/text/overflow checks cover 6,704 viewport records; 32 sampled PNGs support visual review, not manual screenshot inspection of every card.
- All 3,352 raw sources are preserved and structurally reconciled; this is not a fresh human reconciliation of every original source page.
- 144 catalog identities support bidirectional transfer;156 crafting definitions and135 recipes do not make every catalog entry craftable.
- Only Giant Strength currently has the explicit six-child variant/NULL-family-quote contract. Other source Varies families retain source guide appraisals; this migration did not independently reprice them.
- PDF export retains pre-existing plain pipe-table source text and technical source-status wording; functional export checks are not a claim of polished or freshly source-certified exports.
- Private custom/owned armor instances cannot be flattened into ordinary Armory transfers. Arbitrary campaign requirement retirement needs an explicit future save migration.

The original frozen Armory beta and source catalog ZIP are unchanged. No physical tablet deployment or GitHub push was performed. Exact hashes and evidence are in summary.json.
