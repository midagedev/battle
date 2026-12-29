#!/usr/bin/env python3
"""pack.py OUT FILE...: writes Rattle source with each FILE compressed by gzip, as `include_bytes!` isn't there in Rattle.

What a phone has no use for stays behind first: comments, and the spaces between which nothing changes. No name is changed and nothing is moved, so
a file is the same words in the same order, which tools/test_pack.py holds it to. Where this can't tell what a sign is, it leaves that file as it is
but for the lines that are only a comment, and says so.

tools/build.sh calls it for the phone's page: `app.js` is `web::APP_JS` in src/phone/web.rt, which git leaves alone.
"""
import os
import re
import sys
import zlib


class Unsure(Exception): pass


SCRIPT = re.compile(r"""(?P<space>\s+)|(?P<comment>//[^\n]*|/\*.*?\*/)|(?P<word>(?:[\w$#]|\\u)+)|(?P<text>"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')
    |(?P<sign>\.\.\.|=>|[-+]{2}|[^\w\s"'`/])""", re.S | re.X)
PATTERN = re.compile(r"/(?:[^/\\\[\n]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/\w*")
# After these a slash begins a pattern, and after all other words it divides.
BEFORE = set("return typeof case in of delete void throw new else do instanceof yield await".split())


def template(text, at):
    """Where the template that begins at `at` ends. What is in its braces is a script again, and stays as it is written."""
    at += 1
    while text[at] != "`":
        if text[at] == "\\": at += 2
        elif text.startswith("${", at):
            deep, at = 1, at + 2
            for kind, it, begin in words(text, at):
                if it == "{": deep += 1
                elif it == "}": deep -= 1
                if not deep: at = begin + 1; break
            else: raise Unsure("a template without an end")
        else: at += 1
    return at + 1


def words(text, at=0, is_made=False):
    """What a script consists of: the kind, how it is written, and where. `is_made`: by this program, which has asked already what it has to ask."""
    last = ("", "")
    while at < len(text):
        found = SCRIPT.match(text, at)
        if found and found.lastgroup != "sign" or found and found[0] != "/": kind, end = found.lastgroup, found.end()
        elif text[at] == "`": kind, end = "text", template(text, at)
        elif text[at] == "/":
            divides = last[0] in ("text", "pattern") or last[0] == "word" and last[1] not in BEFORE or last[1] == "]"
            # After these it can be either. We write a space after one that divides.
            if last[1] in (")", "}", "++", "--"):
                if not is_made and text[at + 1] not in " =": raise Unsure(f"a slash after {last[1]}, at {text[at:at + 40]!r}")
                divides = True
            found = None if divides else PATTERN.match(text, at)
            if not divides and not found: raise Unsure(f"no pattern at {text[at:at + 40]!r}")
            kind, end = ("sign", at + 1) if divides else ("pattern", found.end())
        else: raise Unsure(f"what is {text[at:at + 40]!r}")
        yield kind, text[at:end], at
        if kind not in ("space", "comment"): last = (kind, text[at:end])
        at = end


def spaced(text, is_made=False):
    """The words, each with whether there is a space before it, or a new line."""
    space = ""
    for kind, it, _ in words(text, 0, is_made):
        if kind == "space" or kind == "comment": space = "\n" if "\n" in it or space == "\n" else " "
        else: yield space, kind, it; space = ""


def needs(before, kind, it):
    """Whether two that stand without a space would be read as something else."""
    was, one = before
    if was in ("word", "pattern") and kind == "word": return True
    # `a + +b`, `a / /b/`, `1 .toFixed()`, and `x-- > 0`, which with `<!` around it was a comment once.
    return one[-1] + it[0] in ("++", "--", "//", "->") or was == "word" and it[0] == "." and one[0].isdigit() or it[0] == "/" and kind == "pattern" and one == "<"


def script(text):
    out, before = [], ("sign", ";")
    for space, kind, it in spaced(text):
        # A new line can be the end of a statement, but not after these, nor before a brace that closes.
        if space == "\n" and (before[1] in ("{", ",", ";", "(", "[") and before[0] == "sign" or it == "}"): space = ""
        elif space == " " and not needs(before, kind, it): space = ""
        out.append(space + it)
        before = kind, it
    return "".join(out) + "\n"


STYLE = re.compile(r"""(?P<space>(?:\s|/\*.*?\*/)+)|(?P<text>"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|url\([^)]*\))|(?P<sign>[{};,:])|(?P<word>(?:(?!/\*|url\()[^\s"'{};,:])+)""", re.S | re.X)


def style(text):
    out, at, waits = [], 0, ""
    while at < len(text):
        found = STYLE.match(text, at)
        if not found: raise Unsure(f"what is {text[at:at + 40]!r}")
        it, at = found[0], found.end()
        if found.lastgroup == "space":
            if not re.search(r"\s", re.sub(r"(?s)/\*.*?\*/", "", it)): raise Unsure(f"a comment within a word: {it!r}")
            waits = " "
            continue
        # A space before a colon says something: `a :hover` isn't `a:hover`.
        if it in ("{", "}", ";", ",") or out and out[-1] in ("{", "}", ";", ",", ":") or not out: waits = ""
        if it == "}" and out and out[-1] == ";": out.pop()
        if waits: out.append(waits)
        out.append(it)
        waits = ""
    return "".join(out) + "\n"


MARKED = re.compile(r"(?<=<script>)(?P<script>.*?)(?=</script>)|(?P<kept><(?P<name>pre|textarea|style)\b.*?</(?P=name)>)|\n\s*", re.S)


def page(text):
    """HTML without its comments, and with a new line for a new line and what follows of spaces: a browser reads any number of them as one."""
    text = re.sub(r"(?s)(?<=\n)[ \t]*<!--.*?-->[ \t]*\n|<!--.*?-->", "", text)
    return MARKED.sub(lambda it: "\n" + script(it["script"]) if it["script"] is not None else it["kept"] or "\n", text)


def smaller(path, text):
    make = {".js": script, ".css": style, ".html": page}[os.path.splitext(path)[1]]
    try: return make(text)
    except Unsure as why:
        print(f"pack.py: {path} goes with its spaces and comments: {why}", file=sys.stderr)
        return re.sub(r"(?m)^[ \t]*//.*\n", "", text) if path.endswith(".js") else text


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
