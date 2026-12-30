#!/bin/bash
# run.sh COMMAND...: runs a command of tools/linux on a Mac, such as `OPT=1 tools/linux/run.sh tools/linux/build.sh`. The compiler is a program
# for x86-64 Linux, and here it runs in a container for this Mac's own processor with a QEMU of its own. The one that comes with Docker as a
# rule is older and gets AVX2 wrong.
#   LINUX_HOME   where the compiler and what is built stay (default: ~/.cache/battle-rattle-linux)
#   CPUS         how many processors it may use (default: 6)
# The container is removed when the command ends. The image `battle-lx-build` stays, for the next time.
set -euo pipefail
here=$(cd "$(dirname "$0")/../.." && pwd)
at=${LINUX_HOME:-$HOME/.cache/battle-rattle-linux}
tarae=$(cd "${TARAE:-$here/../tarae}" && pwd)
yeoul=$(cd "${YEOUL:-$here/../yeoul}" && pwd)
bash "$here/tools/linux/compiler.sh" "$at/dist" > /dev/null
docker image inspect battle-lx-build > /dev/null 2>&1 || docker build --quiet --tag battle-lx-build "$here/tools/linux" > /dev/null
commit=$(git -C "$here" rev-parse --short=12 HEAD)$([ -z "$(git -C "$here" status --porcelain)" ] || echo +)
harness=$HOME/.cache/battle-rattle/port/rattle/bazel/harness
[ -d "$harness" ] || harness=$at
exec docker run --rm --memory 6g --cpus "${CPUS:-6}" --volume "$here:/s/battle" --volume "$tarae:/s/tarae:ro" --volume "$yeoul:/s/yeoul:ro" --volume "$at:/r" --volume "$harness:/harness:ro" \
  --workdir /s/battle --env RATTLE_HOME=/r/dist/rattle --env "RUN=qemu-x86_64 -cpu max" --env CC=x86_64-linux-gnu-gcc --env HARNESS=/harness \
  --env "OPT=${OPT:-}" --env "TEST=${TEST:-}" --env "COMMIT=$commit" --env "TARAE_COMMIT=$(git -C "$tarae" rev-parse --short HEAD)" battle-lx-build "$@"
