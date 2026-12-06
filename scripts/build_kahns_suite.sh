#!/usr/bin/env bash
# Build one verified library, then package those exact bytes into both apps.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
content="$root/outputs/shared-content"
python3 "$root/scripts/build_shared_content.py" --output "$content" --if-current
export KAHNS_SHARED_CONTENT_DIR="$content"
bash "$root/apps/arms-and-equipment/build.sh"
bash "$root/apps/crafttable/build.sh"
python3 - "$root" <<'PY'
import hashlib,sys
from pathlib import Path
from zipfile import ZipFile
root=Path(sys.argv[1]);packs=[]
for file in ['arms-and-equipment-guide-debug.apk','kahns-crafttable-debug.apk']:
 with ZipFile(root/'outputs'/file)as z:packs.append(z.read('assets/shared-content.zip'))
if packs[0]!=packs[1]:raise SystemExit('App libraries differ; do not publish')
print('Both APKs contain identical shared-content.zip SHA256 '+hashlib.sha256(packs[0]).hexdigest())
PY
