#!/bin/bash
# compiler.sh FOLDER: puts the compiler for x86-64 Linux that docs/LINUX.md names into FOLDER/rattle, where RATTLE_HOME of tools/linux/build.sh
# points. A file with another hash is refused before anything in it runs. It is the one that tarae's own CI uses.
set -euo pipefail
name=rattle-3237c1496
hash=e7e6dad7d8a4ef12e2917f84b36c2e97c9a08ac0431539a080a760a063cd9054
folder=${1:?compiler.sh: into which folder?}
mkdir -p "$folder"
file=$folder/$name.tar.gz
[ -f "$file" ] || curl --fail --location --silent --show-error --retry 3 --output "$file" \
  "https://github.com/midagedev/rattle-wasm-llvm/releases/download/$name/$name-x86_64-linux.tar.gz"
sum() { if [ "$(uname)" = Darwin ]; then shasum -a 256 "$1"; else sha256sum "$1"; fi | cut -d" " -f1; }
[ "$(sum "$file")" = "$hash" ] || { echo "compiler.sh: $file is another file than expected" >&2; exit 1; }
[ -d "$folder/rattle" ] || tar xzf "$file" -C "$folder"
echo "$name is in $folder/rattle"
