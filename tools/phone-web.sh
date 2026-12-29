#!/bin/bash
# tools/phone-web.sh [YEOUL]: writes src/phone/engine.rt, the terminal that the phone's page draws with, from a checkout of yeoul
# (by default ../yeoul). It has two files of it, compressed by the Brotli that node has:
#   yeoul.wasm   the engine, compiled by Rattle: INLINE=1500 web/tools/build-rattle.sh, which needs the compiler and minutes, so
#                it is taken as built from web/out/yeoul-rattle.wasm, or from WASM=FILE
#   view.js      what draws it on a canvas: web/view/src, bundled by esbuild (`npm ci` in web/ gets it)
# Not a part of tools/build.sh: a build of battle needs neither node nor a checkout with these two in it.
set -euo pipefail
cd "$(dirname "$0")/.."
yeoul=$(cd "${1:-../yeoul}" && pwd)
wasm=${WASM:-$yeoul/web/out/yeoul-rattle.wasm}
wasm_commit=${WASM_COMMIT:?the commit of yeoul that the module was built from}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
if [ -n "$(git -C "$yeoul" status --porcelain -- web/view)" ]; then echo "phone-web: $yeoul/web/view has changes that are in no commit" >&2; exit 1; fi
node "$yeoul/web/tools/check-abi.mjs" "$wasm" >&2
(cd "$yeoul/web" && node_modules/.bin/esbuild view/src/index.ts --bundle --format=esm --target=es2022 --minify --outfile="$work/view.js" --log-level=warning)
cp "$wasm" "$work/yeoul.wasm"
VIEW_COMMIT=$(git -C "$yeoul" log -1 --format=%H -- web/view/src) WASM_COMMIT=$wasm_commit python3 -I - "$work" src/phone/engine.rt <<'PY'
import hashlib, os, subprocess, sys
work, out = sys.argv[1:]

def packed(path):
    # As small as it goes, with a window that has all of it.
    pack = "const z = require('zlib'), c = z.constants, d = require('fs').readFileSync(process.argv[1]); process.stdout.write(z.brotliCompressSync(d, { params: { [c.BROTLI_PARAM_QUALITY]: 11, [c.BROTLI_PARAM_LGWIN]: 24, [c.BROTLI_PARAM_SIZE_HINT]: d.length } }))"
    return subprocess.run(["node", "-e", pack, path], check=True, stdout=subprocess.PIPE).stdout

def literal(data):
    # A digit after `\0` or a quote would need care, so only what is plain is written as itself.
    lines, line = [], ""
    for byte in data:
        line += chr(byte) if 32 <= byte < 127 and byte not in b'"\\ ' else "\\x%02x" % byte
        if len(line) > 150: lines.append(line); line = ""
    return "\\\n".join(lines + [line])

env = os.environ
text = f"""//! The terminal of the phone's page, compressed with Brotli. Made by `tools/phone-web.sh` out of https://github.com/midagedev/yeoul:
//! don't edit it here. It is source as `include_bytes!` isn't there in Rattle.
//!
//! yeoul.wasm: commit {env['WASM_COMMIT']}, compiled by Rattle (web/tools/build-rattle.sh with INLINE=1500)
//! view.js: commit {env['VIEW_COMMIT']}
"""
for name, file in [("WASM", "yeoul.wasm"), ("VIEW", "view.js")]:
    data = open(os.path.join(work, file), "rb").read()
    small = packed(os.path.join(work, file))
    text += f"\n/// {file}, {len(data)} bytes with the SHA-256 {hashlib.sha256(data).hexdigest()}.\n"
    text += f"pub const {name}_LONG: usize = {len(data)};\n"
    text += f'pub const {name}: &[u8; {len(small)}] = b"\\\n{literal(small)}";\n'
    print(f"{file}: {len(data)} bytes, {len(small)} compressed", file=sys.stderr)
open(out, "w").write(text)
PY
