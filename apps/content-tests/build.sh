#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$root/.cache/android-tools/sdk}}"
jdk="${JAVA_HOME:-$root/.cache/android-tools/jdk/usr/lib/jvm/java-17-openjdk-amd64}"
export JAVA_HOME="$jdk" PATH="$jdk/bin:$PATH"
bt="${ARMORY_BUILD_TOOLS:-$sdk/build-tools/35.0.0}"
if [[ ! -x "$bt/aapt2" ]]; then bt="$sdk/build-tools/android-15"; fi
target="${KAHNS_QA_TARGET:-org.kahns.crafttable}"
case "$target" in org.kahns.crafttable|org.completeguide.armory) ;; *) echo "Unsupported QA target" >&2; exit 2 ;; esac
output="${KAHNS_QA_APK:-$root/outputs/shared-content-tests.apk}"
fixtures="${KAHNS_QA_FIXTURE_DIR:-$root/outputs/content-tests/fixtures}"
if [[ ! -f "$fixtures/fixture-index.json" ]]; then
    echo "Native QA fixtures are missing. Generate the reviewed release's 51 cases first:" >&2
    printf 'python3 %q --output %q\n' "$root/apps/content-tests/fixtures/generate.py" "$fixtures" >&2
    exit 2
fi
# Fail closed on partial generation, changed expectations or altered archives.
python3 "$root/apps/content-tests/fixtures/verify.py" --fixtures "$fixtures" --quick
keystore="${KAHNS_QA_KEYSTORE:-${ARMORY_DEBUG_KEYSTORE:-$root/.cache/android-tools/armory-debug.keystore}}"
if [[ ! -f "$keystore" ]]; then
    echo "The QA APK must use the target app's signing key. Build both app targets with the same local debug key, or set KAHNS_QA_KEYSTORE to the existing target key. See apps/content-tests/README.md." >&2
    exit 2
fi
mkdir -p "$(dirname "$output")"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/assets/fixtures" "$stage/classes" "$stage/native-compile-only" "$stage/dex"
python3 - "$fixtures" "$stage/assets/fixtures" <<'PYFIXTURES'
from pathlib import Path
import json,shutil,sys
source,target=map(Path,sys.argv[1:])
index=json.loads((source/'fixture-index.json').read_text())
shutil.copy2(source/'fixture-index.json',target/'fixture-index.json')
for record in index['records']:shutil.copy2(source/record['file'],target/record['file'])
PYFIXTURES
sed "s/android:targetPackage=\"org.kahns.crafttable\"/android:targetPackage=\"$target\"/" "$root/apps/content-tests/AndroidManifest.xml" > "$stage/AndroidManifest.xml"
"$bt/aapt2" link -I "$sdk/platforms/android-35/android.jar" --manifest "$stage/AndroidManifest.xml" -A "$stage/assets" --debug-mode -0 zip -o "$stage/unsigned.apk"
# Compile against the APIs, but DO NOT bundle repository classes into the test
# APK: runtime tests must execute the actual target app implementation.
javac --release 8 -cp "$sdk/platforms/android-35/android.jar" -d "$stage/native-compile-only" "$root/shared/content/native/"*.java
javac --release 8 -cp "$sdk/platforms/android-35/android.jar:$stage/native-compile-only" -d "$stage/classes" "$root/apps/content-tests/src/"*.java
jar cf "$stage/native-api.jar" -C "$stage/native-compile-only" .
jar cf "$stage/classes.jar" -C "$stage/classes" .
"$bt/d8" --min-api 23 --lib "$sdk/platforms/android-35/android.jar" --classpath "$stage/native-api.jar" --output "$stage/dex" "$stage/classes.jar"
python3 - "$stage" <<'PY'
from pathlib import Path
from zipfile import ZipFile
import sys
p=Path(sys.argv[1])
with ZipFile(p/'unsigned.apk','a')as z:z.write(p/'dex/classes.dex','classes.dex')
PY
"$bt/zipalign" -f 4 "$stage/unsigned.apk" "$stage/aligned.apk"
"$bt/apksigner" sign --ks "$keystore" --ks-pass pass:android --key-pass pass:android --out "$output" "$stage/aligned.apk"

"$bt/apksigner" verify "$output"
printf '%s\n' "$output"
