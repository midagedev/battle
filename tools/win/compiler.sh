#!/bin/bash
# compiler.sh FOLDER: puts the Windows compiler that docs/WINDOWS.md names into FOLDER/rattle, where tools/win/build.sh looks for it. A file with
# another hash is refused before anything in it runs. docs/WINDOWS.md says what was checked in this one: do that again for another.
set -euo pipefail
release=v0.1.0-preview.2
commit=af85f4ed9041bf7df397a6970f3e016a6bbbc3bd # its source, which resources/windows/THIRD_PARTY.txt is made from
hash=3322bc405f150385acb5e304ddab8dc5dbf1b10bbc75e21187eb7cd05106ec1a
from=https://github.com/rattle-foundation/rattle
folder=${1:?compiler.sh: into which folder?}
mkdir -p "$folder/download" "$folder/rattle"
zip=$folder/download/rattle-x86_64-windows-$release.zip
[ -f "$zip" ] || curl --fail --location --silent --show-error --retry 3 --output "$zip" "$from/releases/download/$release/rattle-x86_64-windows.zip"
echo "$hash  $zip" | sha256sum --check --strict --quiet
[ -d "$folder/rattle/rattle-x86_64-windows" ] || python3 -I - "$zip" "$folder/rattle" << 'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as it:
    assert not any(name.startswith(("/", "\\")) or ".." in name.split("/") or ":" in name for name in it.namelist())
    it.extractall(sys.argv[2])
PY
cd "$folder/rattle/rattle-x86_64-windows" && sha256sum --check --strict --quiet SHA256SUMS
echo "Rattle $release for Windows, of $commit"
