# GAZ1 Armory coverage

The review covers the 77-page local scan of Aaron Allston’s *The Grand Duchy of Karameikos*, including the original foldouts. Printed page numbers and PDF page numbers are separate. The scan SHA-256 is `3f90c788cfe58b4cc0d411e7ed34d0b06984bfb700abdc73afba17250c6ec92c`.

## Catalog dispositions

| Disposition | References |
|---|---:|
| GAZ1 card linked to published 2024 equipment or magic item rules | 45 |
| GAZ1 card with a campaign conversion or construction estimate | 77 |
| Duplicate reference linked to a retained card | 1 |
| Mundane cultural reference | 23 |
| Lore or administrative reference | 19 |
| Vehicle reference outside this equipment scope | 2 |
| **Total reviewed index references** | **167** |

The [source index](gaz1-source-index.json) records a disposition for each reference. The [2024 catalog input](gaz1-2024.json) holds each playable card. GAZ1 variants keep their setting identity and link to existing stats when their differences are ownership, culture or appearance. Generic mentions of swords, daggers, maces, warhammers, chain mail, leather armor, plate armor or shields in NPC profiles use the equivalent SRD card. For generic illustrations, heraldry, currency and symbolic gear, the published source establishes their context. The war-helmet depicted on the gold royal is coin imagery. Investiture scrolls are legal documents.

The harbor Ballista and Mangonel use the published 2024 combat profiles with an authored installation estimate. The duplicated Windrush Weir reference is preserved as foldout evidence on the Threshold Removable Fishing Weir card.

Halav’s bronze sword uses the Longsword profile and a replica appraisal. GAZ1 attributes divine provenance to the original. The separate fan artifact treatment has its own Pandius citation. A boss property or +X item bonus comes from the cited item, while NPC ability modifiers remain in the original character profile.

## Sources and conversion basis

- [GAZ1 publisher listing](https://www.dmsguild.com/product/16974/GAZ1-The-Grand-Duchy-of-Karameikos-Basic)
- [Original legacy item rules in the Rules Cyclopedia](https://www.americanroads.us/DandD/DnD_Rules_Cyclopedia.pdf)
- [2024 SRD 5.2.1 equipment and magic-item rules](https://media.dndbeyond.com/compendium-images/srd/5.2/SRD_CC_v5.2.1.pdf)
- [2024 Ballista](https://roll20.net/compendium/dnd5e/Items%3ABallista?expansion=33359&from_listings=true) and [Mangonel](https://roll20.net/compendium/dnd5e/Items:Mangonel?expansion=33359)
- [2024 Bastion design overview](https://www.dndbeyond.com/posts/1828-exploring-bastions-from-the-2024-dungeon-masters) and [2024 object rules](https://www.dndbeyond.com/sources/dnd/br-2024/rules-glossary#Object)
- [Pandius Bargle and Aleena variant research](https://pandius.com/AleenaHalaran.pdf) and [Diego Calugi’s separate relic variants](https://pandius.com/tralrelc.html)

One-time build prices apply to the modeled footprint and include ordinary materials and labor. The card shows maintenance, scope and defenses. Baseline merchant prices for portable items use the neutral campaign rates. Construction uses the separate commissioning and salvage policy. Custom conversions and installation figures are DM-review rules and have yet to be tested at a table.

## Build and verification

The local release pairs content `2026-11-14.408` with app `0.4.375`. To reproduce the package from the frozen catalog or an equivalent baseline archive, run the following commands for a new content version.

```sh
python3 scripts/package_gaz1_catalog.py outputs/SRD_BG3_ver1.zip --version 2026-11-14.408
apps/arms-and-equipment/build.sh outputs/shared-item-catalog-2026-11-14.408.zip
python3 -m unittest discover -s tests -p test_gaz1_catalog.py
```

The finished build passed schema validation for all 122 GAZ1 items and construction data. The full archive-to-APK audit passed for 3,288 items. Each GAZ1 card was opened on two Android emulators and compared with the maintained input for its visible rules, all three price fields, and the modern rules link. Category, regional and cultural filters, proficiency, full-text search, buy-budget sorting and pagination passed on both devices.
