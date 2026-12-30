# arm64.sh: the part of build.sh for ARM64 Linux, which it takes in once the sources are beside each other. Not to be run by itself.
# This compiler does all crates in one step, and the tests in steps, as only one crate is to keep its own.
arm=$(cd "${ARM64_HOME:-$here/../rattle-aarch64-linux}" && pwd)
own=${ARM64_RATTLE:-$HOME/.cache/rattle-aarch64-linux/bin/rattle}
sum() { shasum -a 256 "$1" | cut -d' ' -f1; }
# The one that the tests of docs/LINUX.md were done with.
wanted=f06cd941dac01b07e23dfddf075668c50bc86756cb29737e8cc89b0cee8098ac
[ "$(sum "$own")" = $wanted ] || { echo "build.sh: $own is another compiler than the one that was tested" >&2; exit 1; }
number=$(cat "$here/VERSION")
mkdir -p "$work/tree/main"
if [ -n "${TEST:-}" ]; then cp "$arm"/rattle/bazel/harness/{plain,protocol}.rt "$work/tree/main/"; main=main/plain.rt
else mv "$work/tree/src/main.rt" "$work/tree/main/"; main=main/main.rt; fi
values=(--feature tarae/rattle --env "tarae/CARGO_PKG_VERSION=$v.$number" --env "tarae_vt/CARGO_PKG_VERSION=$v" --env "battle/BATTLE_VERSION=$number" --env battle/BATTLE_LINUX=)
[ -n "${TEST:-}" ] || values+=(--env "battle_main/BATTLE_VERSION=$number ($commit)" --env "battle_main/BATTLE_RELEASE=$number" --env battle_main/BATTLE_NOTICES=battle-linux-arm64-LICENSES.txt)
# A check that fails says in which file, so what is compiled is named from here, without the folders of whoever builds it.
ln -sfn "$arm/rattle/library" "$work/tree/library"
ln -sfn "$yeoul" "$work/tree/yeoul"
ln -sfn "$tarae/crates" "$work/tree/crates"
cd "$work/tree"
if [ -z "${TEST:-}" ]; then
  "$own" build --unproved --target aarch64-linux ${opt:+-O3 --whole-program --no-fallback} --crate-name battle_main --output "$out.new" --threads "${CPUS:-4}" \
    --library-crates "$library" "${values[@]}" \
    core=library/core/src/lib.rt os=library/os/src/lib.rt,core global=library/global/src/lib.rt,core access=library/access/src/lib.rt,core,os \
    alloc=library/alloc/src/lib.rt,core,global heap=library/heap/src/lib.rt,core,os,access,alloc std=library/std/src/lib.rt,core,os,access,heap,global,alloc \
    "yeoul=yeoul/src/lib.rs,$library" "tarae_ring=crates/tarae-ring/src/lib.rs,$library" "tarae_vt=crates/tarae-vt/src/lib.rs,$library,yeoul" \
    "tarae=crates/tarae/src/lib.rs,$library,yeoul,tarae_ring,tarae_vt" "battle=src/lib.rt,$library,yeoul,tarae_ring,tarae_vt,tarae" \
    "battle_main=$main,$library,yeoul,tarae_ring,tarae_vt,tarae,battle"
else
  before=() mirs=()
  step() { # step NAME ROOT [OPTION]...
    local name=$1 root=$2 at=$work/$1
    shift 2
    local front=(--target aarch64-linux --crate-name "$name" --library-crates "$library" ${before[@]+"${before[@]}"} "$@")
    "$own" interface "${front[@]}" --output "$at.rti" --codegen-output "$at.rtc" "$root"
    "$own" mir "${front[@]}" --output "$at.mir" "$root"
    if [ "$name" = battle ]; then "$own" test-list "${front[@]}" --output "$work/tests.txt" "$root"; fi
    before+=(--interface "$at.rti" --codegen-interface "$at.rtc") mirs+=("$at.mir")
  }
  for it in core os global access alloc heap std; do step $it library/$it/src/lib.rt; done
  step yeoul "yeoul/src/lib.rs"
  step tarae_ring "crates/tarae-ring/src/lib.rs"
  step tarae_vt "crates/tarae-vt/src/lib.rs" --env "tarae_vt/CARGO_PKG_VERSION=$v"
  step tarae "crates/tarae/src/lib.rs" --feature tarae/rattle --env "tarae/CARGO_PKG_VERSION=$v.$number"
  step battle "src/lib.rt" --env "battle/BATTLE_VERSION=$number" --env battle/BATTLE_LINUX= --tests
  step battle_main "$main"
  "$own" arm64-link --unproved --target aarch64-linux --crate-name battle_main --library-crates "$library" --output "$out.new" "${mirs[@]}"
  python3 -I "$here/tools/words.py" pack "$(dirname "$out")/words.bin" --made-up
fi
# A system call that this compiler doesn't have only answers ENOSYS, and it doesn't say so. Such a program is refused here.
python3 -I -B "$arm/checks/syscalls.py" --program "$out.new" >&2 || { rm -f "$out.new"; exit 1; }
chmod +x "$out.new"
mv "$out.new" "$out"
ls -l "$out" >&2
