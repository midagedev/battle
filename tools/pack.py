#!/usr/bin/env python3
"""pack.py OUT FILE...: writes Rattle source with each FILE compressed by gzip, as `include_bytes!` isn't there in Rattle.

tools/build.sh calls it for the phone's page: `app.js` is `web::APP_JS` in src/phone/web.rt, which git leaves alone.
"""
import os
import re
import sys
import zlib


def literal(data):
    # A digit after `\0` or a quote would need care, so only what is plain is written as itself.
    return "".join(chr(it) if 32 <= it < 127 and it not in b'"\\' else f"\\x{it:02x}" for it in data)


out, *files = sys.argv[1:]
text = "//! Made by `tools/build.sh` out of the files in `web/`: don't edit it here.\n\n"
for path in files:
    with open(path, "rb") as file:
        data = file.read()
    small = zlib.compressobj(9, zlib.DEFLATED, 31, 9)
    data = small.compress(data) + small.flush()
    name = re.sub(r"\W", "_", os.path.basename(path)).upper()
    text += f'pub const {name}: &[u8; {len(data)}] = b"{literal(data)}";\n'
try:
    with open(out, encoding="utf-8") as file:
        is_same = file.read() == text
except FileNotFoundError:
    is_same = False
if not is_same:
    # In one step, as another build may be reading it.
    new = f"{out}.{os.getpid()}"
    with open(new, "w", encoding="utf-8") as file:
        file.write(text)
    os.replace(new, out)
