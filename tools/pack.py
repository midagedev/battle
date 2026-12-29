#!/usr/bin/env python3
"""pack.py OUT FILE...: writes Rattle source with each FILE compressed by gzip, as `include_bytes!` isn't there in Rattle.

What a phone has no use for stays behind first. Of a style that is comments, and the spaces between which nothing changes: it is the same words in
the same order, which tools/test_pack.py holds it to, and one with a sign that this can't tell stays as it is. Of a script it is the lines that are
only a comment, so no text over several lines may have a line that begins with `//`.

tools/build.sh calls it for the phone's page: `app.js` is `web::APP_JS` in src/phone/web.rt, which git leaves alone.
"""
import os
import re
import sys
import zlib


class Unsure(Exception): pass


STYLE = re.compile(r"""(?P<space>(?:\s|/\*.*?\*/)+)|(?P<text>"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|url\([^)]*\))|(?P<sign>[{};,:])|(?P<word>(?:(?!/\*|url\()[^\s"'{};,:])+)""", re.S | re.X)


def style(text):
    out, at, waits = [], 0, ""
    while at < len(text):
        found = STYLE.match(text, at)
        if not found: raise Unsure(f"what is {text[at:at + 40]!r}")
        it, at = found[0], found.end()
        if found.lastgroup == "space":
            if not re.search(r"(?s)\s", re.sub(r"(?s)/\*.*?\*/", "", it)): raise Unsure(f"a comment within a word: {it!r}")
            waits = " "
            continue
        # A space before a colon says something: `a :hover` isn't `a:hover`.
        if it in ("{", "}", ";", ",") or out and out[-1] in ("{", "}", ";", ",", ":") or not out: waits = ""
        if it == "}" and out and out[-1] == ";": out.pop()
        if waits: out.append(waits)
        out.append(it)
        waits = ""
    return "".join(out) + "\n"


def smaller(path, text):
    if path.endswith(".js"): return re.sub(r"(?m)^[ \t]*//.*\n", "", text)
    if not path.endswith(".css"): return text
    try: return style(text)
    except Unsure as why:
        print(f"pack.py: {path} goes with its spaces and comments: {why}", file=sys.stderr)
        return text


def packed(data):
    # How much memory it takes changes a little of what it finds.
    def with_(memory):
        it = zlib.compressobj(9, zlib.DEFLATED, 31, memory)
        return it.compress(data) + it.flush()
    return min((with_(it) for it in (7, 8, 9)), key=len)


def literal(data):
    # A digit after `\0` or a quote would need care, so only what is plain is written as itself.
    return "".join(chr(it) if 32 <= it < 127 and it not in b'"\\' else f"\\x{it:02x}" for it in data)


def main(out, files):
    text = "//! Made by `tools/build.sh` out of the files in `web/`: don't edit it here.\n\n"
    for path in files:
        with open(path, encoding="utf-8") as file: data = packed(smaller(path, file.read()).encode())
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


if __name__ == "__main__": main(sys.argv[1], sys.argv[2:])
