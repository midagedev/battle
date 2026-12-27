#!/bin/bash
# here.sh [--get PATH]... COMMAND...: in the place of `mbp` when the other MacBook cannot be reached (MBP=docs/film/four/here.sh): the same on this Mac.
while [ "${1:-}" = --get ]; do shift 2; done
cd "$(dirname "$0")/../../.." && exec nice -n 5 "$@"
