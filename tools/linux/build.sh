#!/bin/bash
# build.sh [OUT]: compiles battle for x86-64 Linux, as one file that needs nothing of the machine it runs on (docs/LINUX.md). It runs on Linux.
#   ARCH=arm64 for ARM64, with another compiler, which runs on a Mac with Apple silicon and nowhere else. That program needs the machine's glibc,
#              2.34 or later. ARM64_HOME is the checkout with that compiler's library and checks (default: ../rattle-aarch64-linux), and
#              ARM64_RATTLE the compiler (default: ~/.cache/rattle-aarch64-linux/bin/rattle). None of its machine code is proved: tests are all
#              that speaks for it
#   OPT=1      optimized. What is given to people is
#   TEST=1     the program that runs the library's #[test]s, for tools/linux/test.sh; their list is out/linux-test/tests.txt
#   RUN="..."  what the compiler is started with, as on a machine with another processor: RUN="qemu-x86_64 -cpu max". Older than QEMU 10
#              it gets some of the compiler's AVX2 wrong, and letters in the program are broken. tools/linux/run.sh has all of it for a Mac
#   CC=cc      a C compiler for x86-64 glibc, which only links. No C of ours is compiled
# RATTLE_HOME has bin/rattle and lib/, as compiler.sh puts them there. TARAE and YEOUL are the checkouts beside this one.
set -euo pipefail
here=$(cd "$(dirname "$0")/../.." && pwd)
home=${RATTLE_HOME:-/opt/rattle}
tarae=${TARAE:-$here/../tarae}
yeoul=${YEOUL:-$here/../yeoul}
opt=${OPT:-}; [ "$opt" != 0 ] || opt=
work=${WORK:-$here/out/linux${ARCH:+-$ARCH}${TEST:+-test}${opt:+-opt}}
arch=${ARCH:-x64}
out=${1:-$here/out/battle-linux-$arch}
case $out in (/*) ;; (*) out=$PWD/$out ;; esac
mkdir -p "$work" "$(dirname "$out")"
library=core,os,access,heap,global,alloc,std
read -ra run <<< "${RUN:-}"
rattle() { ${run[@]+"${run[@]}"} "$home/bin/rattle" "$@"; }

below=() exports=() objects=() done=()
add() { below+=(--interface "$1.rti" --codegen-interface "$1.rtc") exports+=("$1.rtg") objects+=("$1.rto"); }
for it in ${library//,/ }; do add "$home/lib/$it"; done

# The Mac's sources with those of src/linux over them, a file there in the place of the one of the same name. Copies, and the same place each
# time, as a check that fails says in which file.
rm -rf "$work/tree"
mkdir -p "$work/tree"
cp -Rp "$here/src" "$work/tree/src"
rm -rf "$work/tree/src/win" "$work/tree/src/linux"
cp -Rp "$here/src/linux/." "$work/tree/src/"

version() { sed -n 's/^version = "\(.*\)"/\1/p' "$1" | sed -n 1p; }
# With the commits, as tools/build.sh has them. A checkout that git won't look into has to be said from outside.
v=$(version "$tarae/crates/tarae/Cargo.toml")+${TARAE_COMMIT:-$(git -C "$tarae" rev-parse --short HEAD)}
commit=${COMMIT:-$(git -C "$here" rev-parse --short=12 HEAD)$([ -z "$(git -C "$here" status --porcelain)" ] || echo +)}

if [ "$arch" = arm64 ]; then . "$here/tools/linux/arm64.sh"; exit; fi

compile() { # compile NAME FOLDER ROOT [OPTION]...
  local name=$1 folder=$2 root=$3 stem=$work/$1 started=$SECONDS key
  shift 3
  local front=(--crate-name "$name" --library-crates "$library" "${below[@]}" "$@")
  cd "$folder"
  key=$({ printf '%s\n' "${front[@]}" "$root" "$opt"; sha256sum "$home/bin/rattle" "$here/tools/linux/build.sh"
    find "$(dirname "$root")" -type f \( -name '*.rt' -o -name '*.rs' -o -name '*.js' \) -print0 | sort -z | xargs -0 sha256sum
    for it in "${done[@]}"; do cat "$work/$it.key"; done; } | sha256sum)
  if [ "$(cat "$stem.key" 2> /dev/null)" != "$key" ]; then
    rm -f "$stem.key"
    if [ -n "$opt" ]; then
      rattle interface "${front[@]}" --output "$stem.rti" --codegen-output "$stem.rtc" "$root"
      rattle bodies "${front[@]}" --output "$stem.rtb" --export-output "$stem.rtg" "$root"
      rattle object --crate-name "$name" --library-crates "$library" --threads "$(nproc)" -O3 --output "$stem.rto" "$stem.rtb" "${exports[@]}"
    else
      rattle interface "${front[@]}" --output "$stem.rti" --codegen-output "$stem.rtc" "$root" & local first=$!
      rattle object "${front[@]}" --baseline --output "$stem.rto" "$root"
      wait $first
    fi
    if [ -n "${TEST:-}" ] && [ "$name" = battle ]; then rattle test-list "${front[@]}" --output "$work/tests.txt" "$root"; fi
    echo "$key" > "$stem.key"
    echo "$name: $((SECONDS - started)) s" >&2
  fi
  add "$stem"
  done+=("$name")
}
compile yeoul "$yeoul" src/lib.rs
compile tarae_ring "$tarae" crates/tarae-ring/src/lib.rs
compile tarae_vt "$tarae" crates/tarae-vt/src/lib.rs --env "tarae_vt/CARGO_PKG_VERSION=$v"
compile tarae "$tarae" crates/tarae/src/lib.rs --feature tarae/rattle --env "tarae/CARGO_PKG_VERSION=$v.$(cat "$here/VERSION")"
compile battle "$work/tree" src/lib.rt --env "battle/BATTLE_VERSION=$(cat "$here/VERSION")" --env battle/BATTLE_LINUX= ${TEST:+--tests}
# In a folder of its own, as a program is compiled again if anything beside it has changed.
main=main/main.rt
mkdir -p "$work/tree/main"
if [ -n "${TEST:-}" ]; then main=main/plain.rt; cp "${HARNESS:?rattle/bazel/harness of the source of the compiler}"/{plain,protocol}.rt "$work/tree/main/"; else mv "$work/tree/src/main.rt" "$work/tree/main/"; fi
compile battle_main "$work/tree" "$main" --env "battle_main/BATTLE_VERSION=$(cat "$here/VERSION") ($commit)" --env "battle_main/BATTLE_RELEASE=$(cat "$here/VERSION")" --env battle_main/BATTLE_NOTICES=battle-linux-LICENSES.txt

# The tests also speak other languages.
[ -z "${TEST:-}" ] || python3 -I "$here/tools/words.py" pack "$(dirname "$out")/words.bin" --made-up

# Rattle calls C and has no C library, so the system's linker makes an image of what is imported, with the library in it, and Rattle's own
# linker adds the program. Statically, so that no version of glibc is asked for. The linker warns of what would still load a part of the
# machine's own, and that is an error here: with an older one the program ends (docs/LINUX.md).
rattle imports --crate-name battle_main --library-crates "$library" --output "$work/imports.o" "${objects[@]}"
"${CC:-cc}" -static -Wl,--fatal-warnings "$work/imports.o" -o "$work/image" -lutil
rattle link --unproved --crate-name battle_main --library-crates "$library" --image "$work/image" --output "$out.new" "${objects[@]}"
chmod +x "$out.new"
mv "$out.new" "$out"
ls -l "$out" >&2
