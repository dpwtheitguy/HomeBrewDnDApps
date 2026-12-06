# DBA Admin final operational review

**Passed with limits** for Armory 0.5.0/code396 and Crafttable 0.7.0/code11. Both use library `1.2e5c08851c276dd162dea004`, database SHA256 `a3fd26ced895e9f955cc70663e4ee89d8b4e9509af61dd8bb114cdcc10c13de7`, and identical installable pack bytes.

Final APK fingerprints are Armory `4449cedfee47adfdb452a92a30a692db17d32944c456b9b11862b53cb156d89e` and Crafttable `25fcd0354a45319ff62dc75ce455feb2af80df2bed581909f030a2fa0749f0e7`.

Both complete **3,352-record source/index audits pass**, as do five independent operations tests. The audit preserves raw source fields, verifies the six authored Giant Strength variants and null family price/budget indices, and permits normalized `Varies` display only for an explicit authored family or an original source record whose rarity is already `varies`. All four source-defined variable-rarity records retain the correct normalized mode and prepared `Varies`/`varies` fields; the authored Giant Strength family brings the effective total to five.

The actual native operations suite now ran separately in **both apps: 108/108 checks passed**, with zero failures. Each run tested the same 51 hashed fixture archives: 49 rejected updates, two valid activations followed by rollback, plus read-lease/peer synchronization, real atomic-pointer write failure and damaged-active recovery. The two actual test manifests identify their separate target packages. The instrumentation DEX files contain only the test class, so tests execute each app’s real repository rather than a bundled replacement. All embedded fixture hashes independently match the final index and baseline.

Private state was compared after every operation in each target context. Additionally, the four real Armory preference XML files for notes, defaults, custom items and the workshop bag were byte-identical before and after its full run. The latest old-APK-to-final upgrade explicitly installed the old APKs first and preserved seven named snapshot fields across both apps. Its database hash is the final `a3fd` generation, and its historical receipt IDs match the latest seeded pre-upgrade journals. This supersedes the earlier candidate-only evidence qualification without relabeling old runs.

The operational findings are closed in the tested scope: strict manifests and document/projection validation, safe content-addressed activation and rollback, prepared-table identity/type coverage, read leases, historical receipt retry semantics, owned-armor compatibility and typed variant handling. The fresh-valid Rope and Samurai candidates demonstrate that coherent content can still be incompatible with existing ownership and must be rejected before activation.

No device was operated by this DBA reviewer. Root supplied Android execution; this reviewer independently reconciled the results, embedded fixtures, manifests, DEX definitions and packaged data. Physical SM-T290, API 23 runtime, TalkBack and iOS remain unverified. Hashes establish integrity relative to a manifest, not publisher authenticity or gameplay correctness. Full application UI/filter/crafting/personality regressions remain root’s separate review scope.

`final-recheck.json` contains exact artifacts, hashed evidence, finding closures and scope qualifications. Prior candidate reports and fixture archives remain preserved in the history folders.
