#!/bin/bash
# window-check.sh [PART...]: builds battle on a Windows machine, tries its window there and brings back pictures into out/window/. Parts are
# keys, pictures, list, plus, find, sizes and numbers of examples/win/window_check.rt; sessions, which is tools/win/sessions-check.py; far, which is
# tools/win/far-check.py; letters, which is tools/win/letters-check.py; and tests, which are those of
# the library. All of them without a PART, but idle, which takes five minutes. The windows of the tests are never in front and never have the focus. WIN_HOST, WIN_FOLDER,
# TARAE and YEOUL are as for run.sh.
#   OPT=1  optimized, but without `tests`
set -euo pipefail
: "${WIN_HOST:?}" "${WIN_FOLDER:?}"
root=$(cd "$(dirname "$0")/../.." && pwd)
far() { ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && $1"; }
mkdir -p "$root/out/window"
parts=("$@"); [ $# -gt 0 ] || parts=(tests keys pictures list plus find sizes sessions far letters numbers)
# It sends the sources too.
BUILD=1 bash "$root/tools/win/run.sh" src/win/main.rt
build="bash src/battle/tools/win/build.sh src/battle/examples/win"
far "${OPT:+OPT=1 }$build/window_check.rt b/window_check.exe" &
first=$!
[ -n "${OPT:-}" ] || far "TESTS=1 $build/window_tests.rt b/window_tests.exe"
wait $first
# None of it may be in the homes of whoever works on that machine.
far "rm -rf b/pictures t/check; mkdir -p b/pictures t/check
  top=\$(wslpath -w .); export TARAE_HOME=\"\$top\\\\t\\\\check\\\\tarae\" BATTLE_HOME=\"\$top\\\\t\\\\check\\\\battle\" WSLENV=TARAE_HOME:BATTLE_HOME
  one() { case \$1 in
      tests) timeout 100 ./b/window_tests.exe;;
      far) timeout 100 python3 -I src/battle/tools/win/far-check.py b/battle.exe;;
      letters) timeout 500 python3 -I src/battle/tools/win/letters-check.py;;
      idle) timeout 400 ./b/window_check.exe idle b/pictures;;
      sessions) timeout 500 python3 -I src/battle/tools/win/sessions-check.py;;
      *) timeout 100 ./b/window_check.exe \$1 b/pictures;;
    esac < /dev/null > b/\$1.txt 2>&1 || echo \"FAILED  \$1 ended with \$?\" >> b/\$1.txt; }
  # One counts what the machine does, one how long a letter takes, one counts the processes, of which sizes has some, and ends whatever of this folder is left after it.
  for it in ${parts[*]}; do case \$it in numbers | sizes | find | sessions) ;; *) one \$it & ;; esac; done; wait
  for it in ${parts[*]}; do case \$it in numbers | sizes | find | sessions) one \$it;; esac; done
  if [ -e t/check/tarae/daemon.sock ]; then ./b/battle.exe daemon stop < /dev/null; fi
  for it in ${parts[*]}; do echo \"== \$it\"; cat b/\$it.txt; done; ls -l b/battle.exe | awk '{print \"battle.exe: \" \$5 \" bytes\"}'" | tee "$root/out/window-check.txt"
case " ${parts[*]} " in *" pictures "* | *" list "* | *" plus "* | *" find "* | *" sessions "*)
  far "cd b/pictures && find . -name '*.bmp' | tar cf - -T -" | tar xf - -C "$root/out/window"
  for it in "$root"/out/window/*.bmp; do sips -s format png "$it" --out "${it%.bmp}.png" > /dev/null; rm "$it"; done;;
esac
! grep -q "^FAILED" "$root/out/window-check.txt"
