#!/bin/bash
# prove.sh: proves the functions in proof/ and then, to show that the proofs aren't empty, breaks each of them in a few
#   ways and expects a refusal. The code is the app's own: proof/source.pl takes it out of src/.
# prove.sh verdict: also proves the standard library below them and links it all into one verdict. Without this, what the
#   library's contracts say is assumed. Not run to its end so far: the library's core needs more than 8 GB, so set LIMIT.
# prove.sh refusals: only the broken ones. prove.sh proofs: only the proofs.
# prove.sh fresh: proves nothing and needs no compiler. Fails if what is proved isn't what was proved last, by the hash in
#   proof/phone/proved, which goes into the commit. tools/test.sh asks this each time.
#
# RATTLE_HOME is as in build.sh. PROVE (default: out/prove) keeps what was checked and a sparse checkout of the
# compiler's repository, 0.5 GB, which has the logic. THREADS is 4, and a step that takes more than LIMIT GB, 8, is killed.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
rattle=${RATTLE_HOME:-$HOME/.cache/battle-rattle}/bin/rattle
at=${PROVE:-$here/out/prove}
limit=${LIMIT:-8}
commit=e55aea5994e86983059ef7f77f05e139abdb7888
library='core global heap alloc os access std'
source=$at/source
mkdir -p "$at"

crate() { # crate FOLDER [FROM TO]: proof/phone with the app's code, and maybe with FROM in it replaced by TO
  rm -rf "$1"
  mkdir -p "$1/src"
  cp -R "$here/proof/phone/specs" "$here/proof/phone/proofs" "$1/"
  perl "$here/proof/source.pl" "$here" "${@:2}" < "$here/proof/phone/lib.rt.in" > "$1/src/lib.rt"
}
hash() { (cd "$1" && find src specs proofs -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256 | cut -d ' ' -f 1); }

if [ "${1:-}" = fresh ]; then
  now=$(mktemp -d)
  trap 'rm -rf "$now"' EXIT
  crate "$now/phone" && [ "$(hash "$now/phone")" = "$(cat "$here/proof/phone/proved")" ] && exit
  echo "prove.sh: a function that is proved, or its proof, has changed since it was proved. Run tools/prove.sh and commit proof/phone/proved" >&2
  exit 1
fi

if [ ! -f "$source/.whole" ]; then
  rm -rf "$source"
  git init -q "$source"
  git -C "$source" remote add origin https://github.com/punnerud/rattle-macos
  git -C "$source" sparse-checkout set --no-cone /rattle/{antt,bazel,library,logic,third_party}/ /rattle/tools/prove/ \
    /rattle/compiler/backend/runtime/ /antt/{lib,port,third_party}/ /x86-model/
  git -C "$source" fetch -q --depth 1 --filter=blob:none origin $commit
  git -C "$source" checkout -q FETCH_HEAD
  touch "$source/.whole"
fi

# Stands for the compiler, but takes the library's own proofs for granted. It has a cache of its own, so nothing
# that it skipped can pass for proved in a verdict.
cat > "$at/rattle-assuming" << END
#!/bin/bash
# $(shasum -a 256 "$rattle" | cut -d ' ' -f 1)
case " $library " in *" \$3 "*) case \$1 in theorem | typing)
  while [ "\$1" != --output ]; do shift; done
  : > "\$2"; exit ;;
esac ;; esac
# Now and then its front end crashes, a race between its threads. That proves and refuses nothing, so once more.
for _ in 1 2 3; do
  "$rattle" "\$@" && exit
  code=\$?
  [ \$code = 139 ] || break
done
exit \$code
END
chmod +x "$at/rattle-assuming"

# Kills a step that takes too much memory, which then counts as failed.
watch() {
  while sleep 2; do
    ps -axo rss=,pid=,args= | awk -v most=$((limit << 20)) -v of="$at/" \
      '$1 > most && $3 ~ /\/rattle$/ && index($0, of) { print $2 }' | while read -r pid; do
      echo "prove.sh: a step took more than $limit GB" >&2
      kill -9 "$pid"
    done
  done
}
watch & watcher=$!
trap 'kill $watcher 2> /dev/null' EXIT

prover() { # prover RATTLE CACHE ARGUMENT...
  "$source/rattle/tools/prove/rattle-prove" --source "$source/rattle" --rattle "$1" --cache "$at/$2" \
    --threads "${THREADS:-4}" "${@:3}"
}

mode=${1:-all}
if [ "$mode" != refusals ]; then
  crate "$at/phone"
  prover "$at/rattle-assuming" assuming --work "$at/phone.work" --prove-only "phone=$at/phone,std"
  echo "proved, given the library's contracts: $(sed -nE 's/^(pub |pub\(crate\) )?fn ([a-z_]*).*/\2/p' "$at/phone/src/lib.rt" | paste -sd ' ' -)"
  hash "$at/phone" > "$here/proof/phone/proved"
fi

if [ "$mode" = all ] || [ "$mode" = refusals ]; then
  count=0
  while IFS= read -r line; do
    case $line in '' | '#'*) continue ;; esac
    from=${line%%@@*} to=${line#*@@}
    crate "$at/broken" "$from" "$to"
    if prover "$at/rattle-assuming" assuming --work "$at/broken.work" --prove-only "phone=$at/broken,std" > "$at/broken.log" 2>&1; then
      echo "FAILED: still proved with '$to' for '$from'"; exit 1
    fi
    # The broken code has to compile and only its proof fail, and not by a name that the proof no longer finds.
    if ! grep -qF 'the theorem step of phone failed (exit 1)' "$at/broken.log" ||
      grep -qE 'has no field|not in scope|has no .* that can be named' "$at/broken.log"; then
      cat "$at/broken.log"; exit 1
    fi
    echo "refused: '$to' for '$from'"
    count=$((count + 1))
  done < "$here/proof/phone/broken"
  echo "$count broken ones refused"
fi

if [ "$mode" = verdict ]; then
  mkdir -p "$at/verdict/src"
  cp "$here/proof/verdict/main.rt" "$at/verdict/src/main.rt"
  mkdir -p "$at/verdict/proofs"
  cp "$here/proof/verdict/Lib.antt" "$at/verdict/proofs/Lib.antt"
  prover "$rattle" proved --work "$at/verdict.work" --output "$at/checked" "phone=$at/phone,std" "verdict=$at/verdict,std,phone"
  "$at/checked" && echo "the verdict holds, and the program ran"
fi
