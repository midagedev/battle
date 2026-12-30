#!/bin/bash
# build.sh MAIN.rt OUT.exe: compiles a program for Windows. It runs on the Windows machine, in WSL, at the top of a folder with
#   rattle/   the package rattle-x86_64-windows of github.com/rattle-foundation/rattle, v0.1.0-preview.2
#   src/      battle, tarae and yeoul side by side, as tools/win/run.sh puts them there. Of battle and tarae the version too
#   b/        what is built
# Options:
#   TESTS=1  MAIN runs the library's tests
#   OPT=1    optimized (-O3) instead of quick to build
set -euo pipefail
main=$1 out=$2
R=rattle/rattle-x86_64-windows std='rattle\rattle-x86_64-windows\std' tools=src/battle/tools/win
work=b/window${TESTS:+-tests}
mkdir -p "$work" b/implib
library=core,os,access,heap,global,alloc,std
below=() objects=() done=()
win() { echo "${1//\//\\}"; }
for it in ${library//,/ }; do
  below+=(--interface "$std\\$it.rti" --codegen-interface "$std\\$it.rtc") objects+=("$std\\$it.rto")
done
compile() { # compile NAME ROOT SOURCES [OPTION]...
  local name=$1 root=$2 sources=$3 stem=$work/$1 key; shift 3
  local front=(--crate-name "$name" --library-crates "$library" --target x86_64-windows "${below[@]}" "$@")
  key=$({ printf '%s\n' "$root" "${front[@]}"; sha256sum "$R/rattle.exe" "$0"
    find $sources -type f \( -name '*.r[ts]' -o -name '*.js' \) -print0 | sort -z | xargs -0 sha256sum
    for it in "${done[@]}"; do cat "$work/$it.sum"; done; } | sha256sum)
  if [ "$(cat "$stem.sum" 2> /dev/null)" != "$key" ]; then
    rm -f "$stem.sum"
    "$R/rattle.exe" interface "${front[@]}" --output "$(win "$stem.rti")" --codegen-output "$(win "$stem.rtc")" "$(win "$root")" < /dev/null &
    local first=$! second=
    if [ -n "${TESTS:-}" ] && [ "$name" = battle_win ]; then
      "$R/rattle.exe" test-list "${front[@]}" --output "$(win "$work/tests.txt")" "$(win "$root")" < /dev/null & second=$!
    fi
    "$R/rattle.exe" object "${front[@]}" --baseline --output "$(win "$stem.rto")" "$(win "$root")" < /dev/null
    wait $first; [ -z "$second" ] || wait $second
    echo "$key" > "$stem.sum"
  fi
  below+=(--interface "$(win "$stem.rti")" --codegen-interface "$(win "$stem.rtc")") objects+=("$(win "$stem.rto")") done+=("$name")
}
s=src/battle/src
# The Mac's modules that know no system. src/win/lib.rt says why they are copied.
for it in agent/opencode/plain agent/plain attach back/plain/opening back/plain/question back/plain/typed base64 boxes brief brief/plain charge clean cover/plain daemon draft far/give far/once find/past find/plain find/things/plain fresh hook/facts hook/kept hook/pi hook/say hosts/branch/plain hosts/chat hosts/post keys last later launch/leave launch/record link/plain list load/plain menu/contact meta most/plain motion notify/watch order pace/plain pasted/plain phone/chat/heard phone/chat/page phone/chat/plain post provider provider/form quota/plain record/pi/plain record/plain restore/kept said/plain seek/plain select settings/text sidebar/said skill/plain start/kept start/plus start/written talk talk/commands theme/plain thing/plain view/place words words/tests words/units worktree/plain; do
  case $it in view/*) to=${it##*/};; *) to=$it;; esac
  mkdir -p "$(dirname "$s/win/$to")"
  cp -p "$s/$it.rt" "$s/win/$to.rt"
done
# What two of them have in them as text.
cp -p $s/agent/opencode.js $s/win/agent/
cp -p $s/hook/pi.js $s/win/hook/
v=$(cat src/tarae/VERSION 2> /dev/null || echo unknown)
version=$(cat src/battle/VERSION.windows)
t=src/tarae/crates
tarae=(--feature tarae_ring/windows --feature tarae/rattle --feature tarae/windows --env "tarae/CARGO_PKG_VERSION=$v.$version")
# The room for the tables of generic code is 256 MiB unless it is said, and Windows counts all of it as used memory, for each
# process. So are the stacks, of 8 MiB. 2 MiB is what Rust gives a thread. A program that needs more than it has of either ends
# without a word.
room=(--table-space "${TABLES:-4194304}")
python3 -I $tools/implib.py b/implib/KernelBase.dll GetProcAddress LoadLibraryExW
if [ -n "${OPT:-}" ]; then
  # The compiler's own `build` does all steps, as optimizing needs the bodies of the crates below.
  built=()
  for it in ${library//,/ }; do built+=("$it=$std\\$it.rti"); done
  crates=("yeoul=src\yeoul\src\lib.rs,$library" "tarae_vt=$(win $t/tarae-vt/src/lib.rs),$library,yeoul"
    "tarae_ring=$(win $t/tarae-ring/src/lib.rs),$library" "tarae=$(win $t/tarae/src/lib.rs),$library,yeoul,tarae_vt,tarae_ring")
  lower=yeoul,tarae_vt,tarae_ring,tarae
  "$R/rattle.exe" build --unproved -O3 --target x86_64-windows --library-crates "$library" "${room[@]}" "${tarae[@]}" \
    --env "tarae_vt/CARGO_PKG_VERSION=$v" --env "battle_win/BATTLE_VERSION=$version" --image 'b\implib\KernelBase.dll' --crate-name battle_main --output "$(win "$out")" \
    "${built[@]}" "${crates[@]}" "battle_win=$(win $s/win/lib.rt),$library,$lower" "battle_main=$(win "$main"),$library,$lower,battle_win" < /dev/null
  python3 -I $tools/resources.py "$out" "$version" src/battle/resources/battle.ico
  exit
fi
compile yeoul src/yeoul/src/lib.rs src/yeoul/src
compile tarae_vt src/tarae/crates/tarae-vt/src/lib.rs src/tarae/crates/tarae-vt/src --env "tarae_vt/CARGO_PKG_VERSION=$v"
compile tarae_ring $t/tarae-ring/src/lib.rs $t/tarae-ring/src --feature tarae_ring/windows
compile tarae $t/tarae/src/lib.rs $t/tarae/src "${tarae[@]:2}"
compile battle_win $s/win/lib.rt $s/win --env "battle_win/BATTLE_VERSION=$version" ${TESTS:+--tests}
compile battle_main "$main" "$(dirname "$main")"
"$R/rattle.exe" link --unproved --target x86_64-windows --library-crates "$library" --crate-name battle_main "${room[@]}" \
  --image 'b\implib\KernelBase.dll' --output "$(win "$out")" "${objects[@]}" < /dev/null
python3 -I $tools/resources.py "$out" "$version" src/battle/resources/battle.ico
