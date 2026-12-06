# DBA Admin — initial migration review

The published baseline is internally consistent:3,352catalog items,144unique/present mappings and byte-identical crafting packs. Full baseline fingerprints, table counts and3352IDs are retained in `outputs/shared-db-2026-11-28/admin/baseline-audit.json`.

The migration needs more than copying the current SQLite file. Current install identity uses a release label rather than the database digest, runtime extraction does not hash bytes, old content is immediately deleted, and transfer compatibility checks only APK versions. These are concrete design requirements for the new installer/compatibility boundary, not claims that the current shipped file is corrupt.

Preserve every private preference namespace and every existing project agreement/receipt. Activate a verified content-addressed generation atomically and retain a previous verified generation for rollback. Expose all shared JSON endpoints from the same active database generation; do not leave independently packaged shadow definitions that can drift. Reject incompatible ID/ruleset/unit changes before inventory debit.

The Giant Strength family pricing finding remains open until variant-aware semantics are implemented consistently. Making both apps copy50gp would make the mistake consistent, not correct.

See initial-review.json for the exact findings, mandatory invariants and final test matrix. This pass used code inspection and read-only extracted-APK probes; no emulator or user state was touched. Final approval awaits the implemented DB/installer, final APK parity and real update/migration evidence.
