#!/bin/bash
# compiler.sh FOLDER: puts the Rattle compiler that docs/RATTLE.md names into FOLDER, for RATTLE_HOME. A file with another
# hash is refused before anything in it runs. Change the release here and there together.
set -euo pipefail
release=rattle-native-aarch64-macos-2026-12-22b
commit=e55aea5994e86983059ef7f77f05e139abdb7888
from=https://github.com/punnerud/rattle-macos
home=$1
mkdir -p "$home/bin" "$home/share/rattle" "$home/download"
cd "$home/download"
for it in rattle-aarch64-macos rattle-lib-aarch64-macos.tar.gz; do
  [ -f "$it" ] || curl --fail --location --silent --show-error --retry 3 --output "$it" "$from/releases/download/$release/$it"
done
shasum -a 256 --check --strict <<'SUMS'
05f614ad5bede6a1458276c4a89bca8214e7f8834dce2878b129820a6de05654  rattle-aarch64-macos
31bd206849cbc63e14c9fff542344a0288f4c296db10c986b12cfc3bfe3599ba  rattle-lib-aarch64-macos.tar.gz
SUMS
install -m 755 rattle-aarch64-macos "$home/bin/rattle"
tar -xzf rattle-lib-aarch64-macos.tar.gz -C "$home/share/rattle"
[ -d "$home/share/rattle/rattle-lib-aarch64-macos/crates/std" ]
# The runtime's C half, the library's sources and the tests' harness. Git checks them against the commit's hash.
if [ ! -d "$home/port/.git" ]; then
  git init --quiet "$home/port"
  git -C "$home/port" remote add origin "$from"
fi
git -C "$home/port" sparse-checkout set --no-cone /rattle/library/ /rattle/compiler/backend/runtime/ /rattle/bazel/harness/
git -C "$home/port" fetch --quiet --depth 1 --filter=blob:none origin "$commit"
git -C "$home/port" checkout --quiet --detach "$commit"
[ "$(git -C "$home/port" rev-parse HEAD)" = "$commit" ]
