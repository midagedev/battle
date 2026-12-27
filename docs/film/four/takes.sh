#!/bin/bash
# takes.sh OUT [WHAT]...: the app's pictures for the film, drawn by the app itself on the other MacBook (`mbp` runs a command there, in this work tree as it is),
# cropped, as lossless webp in OUT. WHAT is list, mac, desk, studio (examples/film4.rt) or start (examples/film4_start.rt); all of them if there is none.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd) out=$1; shift; [ $# -gt 0 ] || set -- list mac desk studio start
mkdir -p "$out"; out=$(cd "$out" && pwd); cd "$here/../../.."
rm -rf out/takes4; mkdir -p out
${MBP:-mbp} --get out/takes4 bash -c 'rm -rf out/takes4; for it; do if [ $it = start ]; then SECONDS_MAX=500 tools/drive.sh film4_start out/takes4; else SECONDS_MAX=500 tools/drive.sh film4 out/takes4 $it; fi || exit 1; done' takes "$@"
python3 "$here/crop.py" out/takes4 "$out"; rm -rf out/takes4
