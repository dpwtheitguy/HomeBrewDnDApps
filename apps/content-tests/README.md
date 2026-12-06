# Native shared-content regression tests

These instrumentation APKs execute the implementation inside the installed
Crafttable or Armory app. Production repository classes are compiled only as an
API reference and **are not bundled into the test APK**.

Use only the disposable `emulator-5584`. These tests import deliberately malformed
content, switch content versions and damage a disposable active database to test
recovery. Never run them on the player's tablet or visible workshop emulator.
Both apps must be installed, signed with the same key, and start with the same
shared-content database fingerprint.

## Generate the authored fixture suite

From the repository root, run:

```sh
python3 apps/content-tests/fixtures/generate.py
```

The defaults read only the reviewed release inputs:

- `builds/kahns-content-latest.zip`
- `builds/kahns-crafttable-latest-debug.apk`

Generated artifacts go to ignored `outputs/content-tests/fixtures/`. No historic
`outputs/shared-db-*` files, PDFs, local source extracts or old generator scripts
are required. The generator rejects a mismatched ZIP/APK pair before mutating
fixture copies. An alternate cache or matching release pair can be selected:

```sh
python3 apps/content-tests/fixtures/generate.py \
  --base builds/kahns-content-latest.zip \
  --apk builds/kahns-crafttable-latest-debug.apk \
  --output /tmp/kahns-content-fixtures
```

The suite preserves the original 51 input scenarios: 45 DBA cases, one typed-price
case, three coherent invalid crafting cases and two owned-armor compatibility
cases. Their fixed expectations are **49 rejected updates and two accepted valid
updates**. The generator recalculates candidate metadata, aliases, document
hashes and database hashes where appropriate. Both positive controls must pass
full canonical semantic validation, not merely checksum checks.

The four authored generators are now checked-in source under `fixtures/`:
`make_update_fixtures.py`, `generate.py` (the former rebase orchestrator),
`generate_native_fixtures.py`, and `make_profile_fixtures.py`. Generated DBs,
fixture ZIPs, cache indexes and APKs must stay outside source control.

To verify a cache independently:

```sh
python3 apps/content-tests/fixtures/verify.py \
  --fixtures outputs/content-tests/fixtures \
  --base builds/kahns-content-latest.zip \
  --apk builds/kahns-crafttable-latest-debug.apk
```

`--quick` checks the exact scenario names/dispositions, baseline and every
archive hash. The APK builder uses this check to reject incomplete generation,
missing archives, altered expectations or stale/tampered cache files.

## Build both instrumentation APKs

Prerequisites are Python3, JDK17, Android SDK platform35/build-tools, adb, and the
**same signing key used for the target apps**. `ANDROID_HOME`/`ANDROID_SDK_ROOT`,
`JAVA_HOME`, and `ARMORY_BUILD_TOOLS` override the existing local tool defaults.
`KAHNS_QA_KEYSTORE` overrides the signing key; otherwise `ARMORY_DEBUG_KEYSTORE`
or `.cache/android-tools/armory-debug.keystore` is used. A downloaded target APK
cannot be instrumented with a different newly generated key.

```sh
KAHNS_QA_TARGET=org.kahns.crafttable \
KAHNS_QA_APK="$PWD/outputs/content-tests/crafttable-content-tests.apk" \
  bash apps/content-tests/build.sh

KAHNS_QA_TARGET=org.completeguide.armory \
KAHNS_QA_APK="$PWD/outputs/content-tests/armory-content-tests.apk" \
  bash apps/content-tests/build.sh
```

Set `KAHNS_QA_FIXTURE_DIR=/tmp/kahns-content-fixtures` when using the alternate
cache above. Without it, the builder uses `outputs/content-tests/fixtures`.
Missing fixtures produce the exact generation command instead of an opaque copy
failure. Existing `KAHNS_QA_TARGET` and `KAHNS_QA_APK` behavior is retained.

### Fresh checkout without the original signing key

Keep private signing keys out of Git. Build both target apps and the test APKs
with one local debug key on the disposable emulator instead. The generator also
materializes the verified release in its `released-content/` cache, allowing
both target builds to use the exact released database without regenerating it
from authoring inputs:

```sh
export KAHNS_SHARED_CONTENT_DIR="$PWD/outputs/content-tests/fixtures/released-content"
bash apps/arms-and-equipment/build.sh
bash apps/crafttable/build.sh
```

The Armory build creates the default local debug keystore when needed; Crafttable
and both QA builds must use that same key. The rebuilt target APK hashes differ
from the published APKs, so identify them as locally rebuilt targets in reports.
Their content fingerprint must still match the generated fixture baseline.

## Execute sequentially on the disposable emulator

Install the matching target pair (published files only when their signing key
is available; otherwise use the locally rebuilt `outputs/` target APKs):

```sh
adb -s emulator-5584 install -r builds/crafttable-companion-arms-and-equipment-debug.apk
adb -s emulator-5584 install -r builds/kahns-crafttable-latest-debug.apk
adb -s emulator-5584 install -r outputs/content-tests/crafttable-content-tests.apk
adb -s emulator-5584 shell am instrument -w \
  org.kahns.content.tests/org.kahns.content.QaInstrumentation
```

The QA package has one package name, so install the Armory-targeted build next
and rerun the same instrumentation command:

```sh
adb -s emulator-5584 install -r outputs/content-tests/armory-content-tests.apk
adb -s emulator-5584 shell am instrument -w \
  org.kahns.content.tests/org.kahns.content.QaInstrumentation
```

Each target reports 54 checks: the 51 input fixtures plus read-lease/signed-peer
sync, atomic-pointer failure, and damaged-active recovery. The complete pair is
108 checks: 98 rejected updates, four accepted updates, and six operational
checks. Require `failed:0`, the intended database baseline, preserved active
selection after rejection, and unchanged player state. The target also writes
`files/shared-content-qa-results.json`; collect it with `adb exec-out run-as` for
that target package. A passing host fixture verification or successful APK build
is not a substitute for these actual native results.

## Host preflight regressions

```sh
python3 -m unittest discover -s apps/content-tests/tests
```

These adversarial tests check incomplete/duplicate scenario inventories, altered
expectations, swapped scenario filenames, changed archive hashes, missing files,
unsafe paths, mixed baselines and the missing-cache build diagnostic. Synthetic
quick fixtures used here do not claim native validity; full positive semantics
and actual native execution remain separate required checks.
