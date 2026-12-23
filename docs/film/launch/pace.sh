#!/bin/bash
# pace.sh: whether the app does on the Mac's own clock what the film shows of forty sessions, 60 pictures a second. Five rounds, one after the
# other, with the optimized app. `rush` in examples/film.rt says what happens. It ends with 1 if fewer than four of the five had every picture in time,
# as other work on the Mac can be in the way of one.
set -euo pipefail
here=$(cd "$(dirname "$0")/../../.." && pwd)
said=$(OPT=1 SECONDS_MAX=300 "$here/tools/drive.sh" film /tmp/none 0 6 size=820x690 list=272 rush real) || true
echo "$said"
[ "$(grep -c ' 0 of 360 frames late .*without the right session: \[\]' <<< "$said")" -ge 4 ]
