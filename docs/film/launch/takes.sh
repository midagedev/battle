#!/bin/bash
# takes.sh DIR [TAKE]...: the pictures that the film is made of, from the real app. One after another; `main` takes some minutes.
# FROM and TO, in seconds, are for a part of a take: what was before happens too, but isn't taken.
set -euo pipefail
here=$(cd "$(dirname "$0")/../../.." && pwd)
dir=$1
shift
[ $# -gt 0 ] || set -- main back logs loom rush phone light
# A small window with a narrow list, all else as it comes. Nothing of the lines about this Mac, at the bottom of the
# list, may come into the film: film.html stops if its camera sees them.
export OPT=1
look="scale=${SCALE:-4} fps=${FPS:-60} list=272"
take() { rm -rf "${dir:?}/$1"; SECONDS_MAX=1500 nice -n 10 "$here/tools/drive.sh" film "$dir/$1" "${@:2}"; }
for it; do
  case $it in
    # One take without a cut. Whatever happens is on the film's beat: 0.6 s. film.html draws the pointer where the clicks are.
    main) take main "${FROM:-0}" "${TO:-22.8}" size=820x690 $look open=sync open-checkout@9.6 1@12.0 open-uploads@19.2 1@19.8 open-offline@20.4 1@21.0 open-search@21.6 1@22.2 ;;
    # The pointer on a session that the person left an hour ago, and then there. From 0.4 on film.html is 0.333 s behind.
    back) take back "${FROM:-0}" "${TO:-6.6}" size=820x620 $look calm over=export open=offline over-export@0.4 open-export@2.6666 off@2.6666 ;;
    # The session of `light` where the film leaves it, on the phone's page in a browser of its own.
    phone) rm -rf "${dir:?}/phone"; mkdir -p "$dir/phone"; SECONDS_MAX=600 nice -n 10 "$here/tools/drive.sh" phone_page "$dir/phone" film "${FROM:-26.4}" "${TO:-31.2}" sync light | grep -v GET ;;
    # By daylight, when nobody asks.
    light) take light "${FROM:-19.2}" "${TO:-36.0}" size=820x690 $look light calm open=sync ;;
    # 100 MB at once, and the whole screen anew 60 times a second. Each is on the Mac's own clock first.
    # 1.12 s is the middle of 60 such runs of `logs` (`logs real` makes 15).
    logs) take logs 0 3 size=820x690 $look calm logs took=1.12 ;;
    loom) take loom 0 2.4 size=820x690 $look calm loom ;;
    # Forty sessions, and the app driven without a pause. First on the Mac's own clock: if it can't follow at 60 pictures a second, there is no take.
    rush) "$here/docs/film/launch/pace.sh" && take rush 0 6 size=820x690 $look rush ;;
    *) echo "takes.sh: what is $it?" >&2; exit 64 ;;
  esac
done
