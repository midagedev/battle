#!/bin/bash
# music.sh OUT [SEED]...: candidates for the film, by ACE Music V1 Flash on this Mac. The service has to be there already (acemusic service start), and whoever
# started it ends it. All are asked for at 120 beats a minute, so that a bar is 2 s. arrange.py puts bars of one of them where the film wants them.
set -euo pipefail
A=~/.cache/bloomery/acemusic/bin/acemusic; mkdir -p "$1"; cd "$1"; shift
printf '[intro]\n\n[instrumental]\n\n[break]\n\n[build]\n\n[drop]\n\n[instrumental]\n\n[build]\n\n[outro]\n' > tags.txt
# The answer of `run` is lost when another song is being made (seen on 2026-12-26), though the song is made: it is taken out of the library then.
one() { [ -s "$1-$s.flac" ] || $A run "$2" -q --lyrics-file "$PWD/tags.txt" --duration 56 --seed "$s" -o "$PWD/$1-$s.flac" || echo "$1-$s is in the library (acemusic list, export)"; echo "$1-$s $(date +%T)"; }
for s in "${@:-1}"; do
  one room "Instrumental warm electronic, 120 BPM, product film music. Starts at once with muted plucks in eighth notes and soft clock-like clicks, light and curious, several small melodies side by side. Then a deep round bass and a soft punchy kick come in together. Tape-warm analog pads, felt piano. A quiet breath in the middle, a build of rising sixteenth plucks, a warm drop with wide chords. Ends on one long held major chord. Tender, confident. No vocals."
  one reel "Instrumental warm electronica, 120 BPM, elegant, forward motion. Marimba-like analog plucks interlock from the first second over a soft pulse, round sub bass, gentle four-on-the-floor kick, wide Juno chords. A break with only pads, then an arpeggio that climbs and grows for four bars like a wheel that turns faster, and lands on a big calm warm chord. No vocals."
done
