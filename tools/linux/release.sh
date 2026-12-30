#!/bin/bash
# release.sh FOLDER: puts what a release has for Linux into FOLDER, on a Mac with Docker: battle-linux-x64, the notices of what is in it, and
# SHA256SUMS. It comes before the Mac's app, which has those hashes built in (LINUX_SUMS of tools/build.sh), so that a machine there loads this
# file and no other. TARAE and YEOUL are as in tools/linux/run.sh. Nothing is uploaded.
#   ARM64=1    also battle-linux-arm64 and its notices. A battle for the Mac that doesn't know of one says that there is none for such a machine
set -euo pipefail
here=$(cd "$(dirname "$0")/../.." && pwd)
out=${1:?release.sh: into which folder?}
mkdir -p "$out"
out=$(cd "$out" && pwd)
stop() { echo "tools/linux/release.sh: $*" >&2; exit 1; }
compiler=$(sed -n 's/^name=rattle-//p' "$here/tools/linux/compiler.sh")
grep -q "for Rattle $compiler" "$here/resources/linux/THIRD_PARTY.txt" || stop "resources/linux/THIRD_PARTY.txt was made for another compiler: see resources/third-party.py"
own=$here/out/battle-linux-x64
OPT=1 bash "$here/tools/linux/run.sh" tools/linux/build.sh out/battle-linux-x64
# As tools/release.sh looks at the Mac's.
has_no_names() {
  # The folders for temporary files that battle knows stand one after the other in the one for ARM64, with nothing between them.
  local found; found=$(strings -a "$1" | sed 's,/api/home,,g; s,/private/tmp/var/tmp/private/var/tmp,,g' | grep -E "/Users/|/private/tmp/[^/]|\.cache/battle-|$(id -un)|$(hostname -s)" || true)
  [ -z "$found" ] || stop "$1 has names from this Mac in it: $(printf %s "$found" | wc -l) or more lines of strings(1)"
  strings -a "$1" | grep -F "battle-for-linux $(cat "$here/VERSION") " > /dev/null || stop "the Mac's battle wouldn't know $1 by its mark"
}
has_no_names "$own"
OPT='' bash "$here/tools/linux/run.sh" sh -c 'qemu-x86_64 -cpu max out/battle-linux-x64 --version && file out/battle-linux-x64 | grep -q "statically linked"' || stop "it doesn't run, or isn't static"
glibc=$(docker run --rm --memory 256m battle-lx-build dpkg-query -W -f '${Version}' libc6-dev-amd64-cross)
cp "$own" "$out/battle-linux-x64"
{ cat "$here/LICENSE"; printf '\nThe glibc in battle-linux-x64 is of the package libc6-dev-amd64-cross %s of Debian.\n\n' "$glibc"; cat "$here/resources/linux/THIRD_PARTY.txt"; } > "$out/battle-linux-LICENSES.txt"
files=(battle-linux-x64)
if [ -n "${ARM64:-}" ]; then
  notices=$here/resources/linux/THIRD_PARTY-arm64.txt own=$here/out/battle-linux-arm64
  base=$(sed -n 's/^commit=//p' "${ARM64_HOME:-$here/../rattle-aarch64-linux}/linux-compiler.sh")
  grep -q "for Rattle $base" "$notices" || stop "$notices was made for another compiler: see resources/third-party.py"
  ARCH=arm64 OPT=1 bash "$here/tools/linux/build.sh" "$own"
  has_no_names "$own"
  docker run --rm --platform linux/arm64 --memory 256m --volume "$here/out:/o:ro" debian:12-slim /o/battle-linux-arm64 --version || stop "the one for ARM64 doesn't run"
  cp "$own" "$out/battle-linux-arm64"
  { cat "$here/LICENSE"; echo; cat "$notices"; } > "$out/battle-linux-arm64-LICENSES.txt"
  files+=(battle-linux-arm64)
fi
(cd "$out" && shasum -a 256 "${files[@]}" | tee SHA256SUMS)
