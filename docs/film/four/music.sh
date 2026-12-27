#!/bin/bash
# music.sh OUT [SEED]...: candidates for the film, by ACE Music V1 Flash on this Mac. The service has to be there already (acemusic service start), and whoever
# started it ends it. All are asked for at 120 beats a minute, so that a bar is 2 s, the first drop is at 8 s (the last row falls into its place there).
set -euo pipefail
A=~/.cache/bloomery/acemusic/bin/acemusic; mkdir -p "$1"; cd "$1"; shift
printf '[intro]\n\n[build]\n\n[drop]\n\n[instrumental]\n\n[break]\n\n[instrumental]\n\n[outro]\n' > tags.txt
# The answer of `run` is lost when another song is being made (seen on 2026-12-26), though the song is made: it is taken out of the library then.
one() { [ -s "$1-$s.flac" ] || $A run "$2" -q --lyrics-file "$PWD/tags.txt" --duration 46 --seed "$s" -o "$PWD/$1-$s.flac" || echo "$1-$s is in the library (acemusic list, export)"; echo "$1-$s $(date +%T)"; }
for s in "${@:-1}"; do
  one warm "Instrumental warm electronic, 120 BPM, product film music. Starts with a lonely soft synth pluck and air, no drums, for four bars; a short riser; then a deep round bass and a soft punchy kick drop in together. Felt piano chords, tape-warm analog pads, sparse clicky percussion. Confident, spacious, cozy. Ends on one held chord. No vocals."
  one pluck "Instrumental melodic house, 120 BPM, elegant and modern. Quiet intro of scattered muted plucks for four bars that tighten into one pattern, half a beat of silence, then a big warm drop: round sub bass, four-on-the-floor kick, wide Juno chords. Marimba motif, brushed hats. Breakdown near two thirds, gentle ending. No vocals."
  one slow "Instrumental downtempo electronica, 120 BPM half-time, cinematic. Intro of deep warm drone and ticking wooden percussion for four bars, tension, then a heavy soft half-time drop with round 808-like bass, big finger-snap, glowing Rhodes chords. Minimal, premium, a lot of space. Resolves to a calm major chord at the end. No vocals."
done
