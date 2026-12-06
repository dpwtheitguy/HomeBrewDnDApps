#!/usr/bin/env bash
set -euo pipefail
app_dir="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$app_dir/../.." && pwd)"
local_tools="$root/.cache/android-tools"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$local_tools/sdk}}"
jdk="${JAVA_HOME:-$local_tools/jdk/usr/lib/jvm/java-17-openjdk-amd64}"
if [[ -d "$jdk/bin" ]]; then export JAVA_HOME="$jdk" PATH="$jdk/bin:$PATH"; fi
build_tools="${ARMORY_BUILD_TOOLS:-$sdk/build-tools/35.0.0}"
if [[ ! -x "$build_tools/aapt2" ]]; then build_tools="$sdk/build-tools/android-15"; fi
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/assets/web/images/types" "$stage/classes" "$stage/dex" "$root/outputs"
cp "$app_dir"/web/* "$stage/assets/web/"
cp "$root/shared/crafting/engine.js" "$stage/assets/web/engine.js"
content="${KAHNS_SHARED_CONTENT_DIR:-$root/outputs/shared-content}"
if [[ -z "${KAHNS_SHARED_CONTENT_DIR:-}" ]]; then
    python3 "$root/scripts/build_shared_content.py" --output "$content" --if-current
fi
python3 "$root/scripts/stage_shared_content_assets.py" "$content" "$stage/assets"
cp "$root/shared/content/web/"* "$stage/assets/web/"
platform="$sdk/platforms/android-35/android.jar"
"$build_tools/aapt2" compile --dir "$app_dir/res" -o "$stage/resources.zip"
"$build_tools/aapt2" link -I "$platform" --manifest "$app_dir/AndroidManifest.xml" -A "$stage/assets" --debug-mode -o "$stage/unsigned.apk" "$stage/resources.zip"
javac --release 8 -cp "$platform" -d "$stage/classes" "$app_dir"/src/*.java "$root/shared/crafting/native/ExchangeStore.java" "$root/shared/content/native/"*.java
jar cf "$stage/classes.jar" -C "$stage/classes" .
"$build_tools/d8" --min-api 23 --lib "$platform" --output "$stage/dex" "$stage/classes.jar"
python3 - "$stage" <<'PY'
from pathlib import Path
from zipfile import ZipFile
import sys
p=Path(sys.argv[1])
with ZipFile(p/'unsigned.apk','a') as z:z.write(p/'dex/classes.dex','classes.dex')
PY
"$build_tools/zipalign" -f 4 "$stage/unsigned.apk" "$stage/aligned.apk"
"$build_tools/apksigner" sign --ks "$local_tools/armory-debug.keystore" --ks-pass pass:android --key-pass pass:android --out "$stage/signed.apk" "$stage/aligned.apk"
"$build_tools/apksigner" verify "$stage/signed.apk"
mv "$stage/signed.apk" "$root/outputs/kahns-crafttable-debug.apk"
printf '%s\n' "$root/outputs/kahns-crafttable-debug.apk"
