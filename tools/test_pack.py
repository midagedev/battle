#!/usr/bin/env python3
"""test_pack.py: whether the page's styles say the same after tools/pack.py. tools/test.sh runs it."""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pack  # noqa: E402

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "phone", "web")

# What becomes of each.
STYLES = {
    "a :hover , b { color : red ; margin : 0 auto; }  /* so */\n": "a :hover,b{color :red;margin :0 auto}\n",
    "@media (min-width: 1px) and (hover) { .a > b + c { width: calc(1px + 2px) !important } }": "@media (min-width:1px) and (hover){.a > b + c{width:calc(1px + 2px) !important}}\n",
    '.a::before { content: "a ; {  /* no */"; background: url(data:a;b,  c) }': '.a::before{content:"a ; {  /* no */";background:url(data:a;b,  c)}\n',
    ":root { --a: ; --b: 1px }\n/* one */ /* two */ .b { }": ":root{--a:;--b:1px}.b{}\n",
}
UNSURE = ['a { content: "open }', ".a/* so */.b { }"]


def main():
    for before, after in STYLES.items(): assert pack.style(before) == after, (before, pack.style(before))
    for it in UNSURE:
        try: pack.style(it)
        except pack.Unsure: continue
        raise AssertionError(f"nobody can tell what this is: {it}")
    bare = lambda it: re.sub(r"\s|;(?=\s*\})", "", re.sub(r"(?s)/\*.*?\*/", "", it))
    files = sorted(glob.glob(WEB + "/*.css"))
    assert files
    for path in files:
        text = open(path, encoding="utf-8").read()
        # None of ours is written so that it can't be told.
        small = pack.style(text)
        assert small == pack.smaller(path, text) and len(small) < len(text) and bare(text) == bare(small), path
        print(f"{os.path.basename(path)} says the same: {len(text)} letters, {len(small)} of them left")


if __name__ == "__main__": main()
