#!/bin/bash
# build.sh [OUT]: compiles battle with Rattle, crate by crate and without proofs, and links it with the Mac's frameworks.
#   MAIN=file.rt   another program on top of the same library, such as examples/window.rt
#   TEST=1         the program that runs the library's #[test]s; use tools/test.sh
#   OPT=1          optimized: specializes, inlines and allocates registers. It also compiles Rattle's library, once
#   LINUX_SUMS=FILE  the SHA256SUMS of the files for Linux that go out with this version. The app then has a Linux machine load its file from the
#                  release (docs/WHY.md L4). Without this the person is asked for the file
#   WORDS=FILE     where the languages go (default: words.bin beside OUT)
#   SHRINK=0       leaves the optimized code as the compiler made it. Without this, tools/shrink.py takes out what is unused
#                  and what is there twice
#
# RATTLE_HOME has the compiler for Apple silicon and what belongs to it (default: ~/.cache/battle-rattle):
#   bin/rattle                              a release of github.com/punnerud/rattle-macos
#   share/rattle/rattle-lib-aarch64-macos   its library bundle
#   port                                    a checkout of its commit, for the runtime's C half
# TARAE and YEOUL are checkouts of github.com/midagedev/tarae and yeoul (default: beside this one).
set -euo pipefail
# After what the person does on this Mac, however many of these run.
renice -n 10 -p $$ > /dev/null 2>&1 || true
here=$(cd "$(dirname "$0")/.." && pwd)
home=${RATTLE_HOME:-$HOME/.cache/battle-rattle}
tarae=${TARAE:-$here/../tarae}
yeoul=${YEOUL:-$here/../yeoul}
opt=${OPT:-}
[ "$opt" != 0 ] || opt=
# An optimized one takes every core for minutes. Several from several checkouts, one after the other, are all through sooner, and the Mac can be used.
if [ -n "$opt" ] && [ -z "${BATTLE_OPT_TURN:-}" ] && [ -x /usr/bin/lockf ]; then
  BATTLE_OPT_TURN=1 exec /usr/bin/lockf -k "/tmp/battle-opt.$(id -u)" bash "$0" "$@"
fi
work=${WORK:-$here/out/build${TEST:+-test}${opt:+-opt}}
mkdir -p "$work"
library=core,os,access,global,alloc,heap,std
out=${1:-$here/out/battle}
main=${MAIN:-$here/src/main.rt}
tests=()
if [ -n "${TEST:-}" ]; then main=$home/port/rattle/bazel/harness/plain.rt tests=(--tests); fi

# A check that fails says in which file, so the executable has the name of each one. From here they are short, and don't
# have the name of whoever built it.
for it in home tarae yeoul work out main ${LINUX_SUMS:+LINUX_SUMS}; do case ${!it} in (/*) ;; (*) printf -v "$it" %s "$PWD/${!it}" ;; esac; done
cd "$here"

rattle() { "$home/bin/rattle" "$@"; }
below=() objects=() exports=()
add() { # add INTERFACE CODEGEN OBJECT
  below+=(--interface "$1" --codegen-interface "$2")
  objects+=("$3")
}
# The optimizer takes a crate's bodies, and those that the crates below let it copy.
optimized() { # optimized STEM ROOT OPTION...
  local stem=$1 root=$2
  shift 2
  rattle bodies "$@" --output "$stem.rtb" --export-output "$stem.rtg" "$root"
  rattle object "$@" --output "$stem.rto" "$stem.rtb" ${exports[@]+"${exports[@]}"} 2> "$stem.notes" \
    || { cat "$stem.notes" >&2; return 1; }
}
for it in ${library//,/ }; do
  at=$(echo "$home/share/rattle/rattle-lib-aarch64-macos/crates/$it"/*/)
  object=$at$it.object
  if [ -n "$opt" ]; then
    # The bundle has no bodies, so they come from its sources. Its folders are named after what is in them.
    stem=$here/out/library-opt/$it-$(basename "$at")
    mkdir -p "$here/out/library-opt"
    if [ ! -f "$stem.done" ] || [ "$home/bin/rattle" -nt "$stem.done" ]; then
      cd "$home/port/rattle"
      optimized "$stem" "library/$it/src/lib.rt" --crate-name "$it" --library-crates "$library" \
        --target aarch64-macos ${below[@]+"${below[@]}"}
      cd "$here"
      touch "$stem.done"
    fi
    exports+=("$stem.rtg") object=$stem.rto
  fi
  add "$at$it.interface" "$at$it.codegen-interface" "$object"
done

compile() { # compile NAME ROOT [OPTION]...
  local name=$1 root=${2#"$here/"} stem=$work/$1
  shift 2
  local front=(--crate-name "$name" --library-crates "$library" --target aarch64-macos "${below[@]}" "$@")
  # Not again if neither the crate, what is below it, nor the compiler has changed.
  local key
  key=$({ printf '%s\n' "${front[@]}" "$root" "$opt"; stat -f '%m %z' "$home/bin/rattle"
    find "$(dirname "$root")" -type f \( -name '*.rt' -o -name '*.rs' -o -name '*.js' -o -path '*/web/*' \) -print0 | sort -z | xargs -0 shasum
    for it in "${below[@]}" ${exports[@]+"${exports[@]}"}; do case $it in ("$work"/*) shasum "$it" ;; esac; done; } | shasum)
  local listed=
  # The names of the tests take the compiler as long as the interface does.
  if [ "$name" = battle ] && [ -n "${TEST:-}" ]; then listed=$work/tests.txt; fi
  if [ -f "$stem.rto" ] && { [ -z "$listed" ] || [ -f "$listed" ]; } && [ "$(cat "$stem.key" 2> /dev/null)" = "$key" ]; then
    add "$stem.rti" "$stem.rtc" "$stem.rto"
    [ -z "$opt" ] || exports+=("$stem.rtg")
    return
  fi
  rm -f "$stem.key"
  # None of these needs another.
  rattle interface "${front[@]}" --output "$stem.rti" --codegen-output "$stem.rtc" "$root" &
  local first=$! second=
  if [ -n "$listed" ]; then rattle test-list "${front[@]}" --output "$listed" "$root" & second=$!; fi
  if [ -n "$opt" ]; then
    optimized "$stem" "$root" "${front[@]}"
  else
    rattle object "${front[@]}" --baseline --output "$stem.rto" "$root"
  fi
  wait $first
  [ -z "$second" ] || wait $second
  [ -z "$opt" ] || exports+=("$stem.rtg")
  echo "$key" > "$stem.key"
  add "$stem.rti" "$stem.rtc" "$stem.rto"
}
version() { sed -n 's/^version = "\(.*\)"/\1/p' "$1" | sed -n 1p; }
# With the commit, so that an app can tell another daemon from its own.
v=$(version "$tarae/crates/tarae/Cargo.toml")+$(git -C "$tarae" rev-parse --short HEAD 2> /dev/null || echo unknown)
compile yeoul "$yeoul/src/lib.rs"
compile tarae_ring "$tarae/crates/tarae-ring/src/lib.rs"
compile tarae_vt "$tarae/crates/tarae-vt/src/lib.rs" --env "tarae_vt/CARGO_PKG_VERSION=$v"
# And with battle's own: what the daemon does for battle changes without a commit there (`src/daemon.rt`, `fit`).
compile tarae "$tarae/crates/tarae/src/lib.rs" --feature tarae/rattle --env "tarae/CARGO_PKG_VERSION=$v.$(cat VERSION)"
# The phone's page, compressed: as it is, it would be a quarter of a megabyte.
/usr/bin/python3 -I "$here/tools/pack.py" src/phone/web.rt src/phone/web/{index.html,drawing.html,{app,chat,drawing,file,folders,lead,link,picture,push,said,sw,term,thumbs,voice,words}.js,app.css}
# The languages, in a file beside the executable, or where bundle.sh wants it. Only the former has the made-up language for tests.
if [ -n "${WORDS:-}" ]; then /usr/bin/python3 -I "$here/tools/words.py" pack "$WORDS"; else /usr/bin/python3 -I "$here/tools/words.py" pack "$(dirname "$out")/words.bin" --made-up; fi
linux=
[ -z "${LINUX_SUMS:-}" ] || linux=$(awk '$2 ~ /^[*]?battle-linux-(x64|arm64)$/ { sub("[*]", "", $2); printf "%s%s=%s", (n++ ? "," : ""), $2, $1 }' "$LINUX_SUMS")
[ -z "${LINUX_SUMS:-}" ] || [ -n "$linux" ] || { echo "build.sh: $LINUX_SUMS names no file of battle for Linux" >&2; exit 1; }
compile battle "$here/src/lib.rt" --env "battle/BATTLE_VERSION=$(cat VERSION)" --env "battle/BATTLE_LINUX=$linux" ${tests[@]+"${tests[@]}"}
# As in what bundle.sh writes into Info.plist, for `battle --version`.
commit=$(git rev-parse --short=12 HEAD 2> /dev/null || echo unknown)
[ -z "$(git status --porcelain 2> /dev/null)" ] || commit=$commit+
compile battle_main "$main" --env "battle_main/BATTLE_VERSION=$(cat VERSION) ($commit)"

runtime=$home/port/rattle/compiler/backend/runtime/darwin
for it in shim threads; do
  [ "$work/$it.o" -nt "$runtime/$it.c" ] || clang -arch arm64 -O2 -c "$runtime/$it.c" -o "$work/$it.o"
done
link() {
  rattle link --unproved --target aarch64-macos --library-crates "$library" --crate-name battle_main --output "$work/linked.o" "$@"
}
# It goes on without that if it can't, such as with another compiler, which is what shrink.py then says.
shrunk() {
  [ -n "$opt" ] && [ "${SHRINK:-}" != 0 ] || return 1
  local pass=(/usr/bin/python3 -I "$here/tools/shrink.py") done=1
  rm -rf "$work/shrunk"
  "${pass[@]}" objects "$work/shrunk" battle_main "${objects[@]}" && link "$work/shrunk"/*.rto &&
    "${pass[@]}" linked "$work/shrunk" "$work/linked.o" && done=0
  rm -rf "$work/shrunk"
  [ $done = 0 ] || echo "build.sh: the executable will be larger than it could be, and is otherwise the same" >&2
  return $done
}
shrunk || link "${objects[@]}"
# The frameworks are loaded at their first use, and AppKit when `mac::objc::class` first looks for one of its classes. The
# daemon, the keepers and the command line are this same file and use none, which saves each of them memory and time.
delayed=()
for it in AppKit CoreText CoreGraphics ImageIO CoreFoundation; do delayed+=("-Wl,-delay_framework,$it"); done
# For each function, the linker would list that nothing is known of how to unwind it. A panic doesn't unwind, and what walks
# the stack goes by the frame pointers.
[ -z "$opt" ] || delayed+=(-Wl,-no_compact_unwind)
# The linker says that it ignores this for CoreGraphics, and then does it.
cc -arch arm64 "$work/linked.o" "$work/shim.o" "$work/threads.o" "${delayed[@]}" -o "$out" \
  2> >(grep -v "delay-init link with .*/CoreGraphics' will be ignored" >&2)
