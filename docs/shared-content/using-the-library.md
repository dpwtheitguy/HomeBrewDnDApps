# One reference library for both apps

Arms and Equipment and Crafttable now package identical copies of `kahns-content.db`. The master ZIP contains this database and its integrity/compatibility manifest. Build both together with `bash scripts/build_kahns_suite.sh` to prevent independent index generation. Content versioning is separate from app versioning.

In either app, open **About → Shared library**. You can import a trusted local library ZIP, copy the companion app's library, restore the compatible previous library or return to the included library. Imports validate before activation. A checksum detects changed bytes; it does not authenticate an unknown publisher. Retain the normal APK signing key for companion access and sideload upgrades.

If the apps use different libraries, synchronize them before moving items. Inventory transfers require supported identity mappings as well as matching library bytes. The searchable catalog has 3,352 entries; 144 currently have bidirectional Crafttable mappings. Unsupported items remain searchable but cannot be transferred. The workshop currently provides 156 item definitions and 135 recipes, not recipes for every catalog entry.

Library updates do not copy or replace owned inventories, notes, custom items, personal crafting projects or receipts. Those remain private to each app. Started projects keep their agreed rules and costs. Rollback concerns reference data; it is not an undo of purchases or crafting.

## Build and test boundaries

The existing frozen Armory beta APK and source-catalog ZIP remain separate historical release artifacts. Reviewed integration APKs are published to `builds/kahns-crafttable-latest-debug.apk` and `builds/crafttable-companion-arms-and-equipment-debug.apk`; the separately versioned installable content pack is `builds/kahns-content-latest.zip`. Local files are not on GitHub until explicitly pushed.

The shared installer requires a compatible schema and engine contract. Arbitrary campaign requirement retirement has no automatic save migration. Future class progression, spell/action schemas and a merged suite remain extension work. See [regression lessons](regression-lessons.md) and the dated review reports for executed checks and device limits.

```mermaid
flowchart TD
    S[Reviewed source records and recipes] --> B[One deterministic content build]
    B --> P[Versioned database and update ZIP]
    P --> A[Armory reference copy]
    P --> C[Crafttable reference copy]
    A <-->|Validated companion library sync| C
    A --> AS[Private inventory, notes and custom items]
    C --> CS[Private materials, projects and receipts]
```

Library sync updates the two reference copies. Item transfers use a separate receipt protocol and only supported identity mappings; neither mechanism copies the other app's private save.

The personality evidence gate verifies exact published APK/pack/manifest bytes
when their local `outputs/` copies are absent in a clean checkout. An existing
local artifact always takes precedence: a changed, unreviewed build still fails
instead of being concealed by a published fallback. This validates recorded
approval and hashes; it does not rerun agents or Android tests. See
`apps/content-tests/README.md` for the reproducible native fixture workflow.
