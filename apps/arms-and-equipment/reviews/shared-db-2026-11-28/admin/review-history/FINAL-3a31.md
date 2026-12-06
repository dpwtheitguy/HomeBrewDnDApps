# DBA Admin final operational review

**Passed with limits** for Armory 0.5.0/code396 and Crafttable 0.7.0/code11, using library `1.591b288b330622862f36a55b` and database SHA256 `3a31ffc70da56fbc0697300b68748839740862927d5046ff4685361881532864`.

The actual APKs contain identical database, manifest and pack bytes. Both complete 3,352-record source/index audits pass, including the exact six Giant Strength variants, null family price/budget indices, and the corrected `Varies`/`varies` display and filter fields. The historical APK audit still passes.

Five independent operations tests pass. All 51 fixture files were independently hashed and checked against the files actually embedded in the instrumentation APK. The root-executed Android run passed **54/54 checks**: 49 invalid or incompatible imports rejected, two valid updates activated and rolled back, plus read-lease/peer synchronization, atomic-pointer write failure and damaged-active recovery. Every rejected update retained the active pointer and the tested private state. The instrumentation DEX contains only its test class, so it exercises the actual target app implementation rather than a bundled replacement repository.

The import instrumentation targets **Crafttable**. Its private-state snapshots should not be reported as separately running all imports against Armory’s actual preferences. A separate old-APK upgrade run preserves seven named fields across both apps, and the common repository implementation is compiled into each. Earlier upgrade and Custom UI repair evidence retains its original candidate fingerprints; final database, fixture and native-import evidence binds the current APKs.

The operational findings are closed in the tested scope: strict manifests and complete document/projection validation, safe content-addressed activation and rollback, prepared-table identity/type coverage, read leases, historical receipt retry semantics, owned-armor capability compatibility and typed family/variant handling. The fresh-valid Rope and Samurai candidates demonstrate a useful distinction: internally coherent content can still be incompatible with existing ownership, and must be rejected before activation.

No device was operated by this DBA reviewer. Root and the experience reviewers supplied Android execution. Physical SM-T290, API 23 runtime, TalkBack and iOS remain unverified. Hashes establish integrity relative to a manifest, not publisher authenticity or source-rule correctness. The remaining full application regressions belong to root and the other reviewers.

`final-recheck.json` contains exact APK fingerprints, hashed evidence, finding closures and these scope qualifications. Original source observations, old fixture archives and interim reports remain available rather than being overwritten as final passes.
