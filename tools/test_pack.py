#!/usr/bin/env python3
"""test_pack.py: whether the page's files say the same after tools/pack.py. tools/test.sh runs it.

Of the files themselves: the same words in the same order, and where a new line went, none could have ended a statement. That a word is what
pack.py takes it for is tried with short scripts, which JavaScriptCore, as Safari has it, runs before and after."""
import glob
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pack  # noqa: E402

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "phone", "web")

# Each gives something, which has to be the same, and as short as it says.
SCRIPTS = {
    'const a = 6, g = 2; return a / g / 1; // a / b': "const a=6,g=2;return a/g/1;\n",
    'let n = 1\nlet m = 2\nreturn [n, m]': "let n=1\nlet m=2\nreturn[n,m]\n",
    'const f = () => { return\n  5 }; return String(f())': "const f=()=>{return\n5};return String(f())\n",
    'let i = 1, j = 1\n+ +i\nj\n++i\nreturn [i, j, i - -j, i + +j, i-- > 0]': "let i=1,j=1\n+ +i\nj\n++i\nreturn[i,j,i- -j,i+ +j,i-- >0]\n",
    'return "// no" + \'/* "no" */\' + `a  ${ `b  ${ "}" }  ` }  // no\n  c`': 'return"// no"+\'/* "no" */\'+`a  ${ `b  ${ "}" }  ` }  // no\n  c`\n',
    'return "a/b  c".split(/[/"]  */).concat("x".replace(/x/g, "/")) /* so */': 'return"a/b  c".split(/[/"]  */).concat("x".replace(/x/g,"/"))\n',
    'const s = "1  2"; return [typeof /a/, /\\/\\/ "/.source, s in {}, 1 .toFixed(1), 1.5 .toFixed(0)]':
        'const s="1  2";return[typeof/a/,/\\/\\/ "/.source,s in{},1 .toFixed(1),1.5 .toFixed(0)]\n',
    'const o = { a: 1, // one\n  b: 2,\n\n  /* two\n  */ c: 3 }\n;[o.a].map(it => it)\nreturn o': "const o={a:1,b:2,c:3}\n;[o.a].map(it=>it)\nreturn o\n",
    'let x = 3\nif (x) x = (x + 1) / 2\nelse x = 0\nfor (;;) { break }\ndo x++; while (x < 9)\nreturn x': "let x=3\nif(x)x=(x+1)/2\nelse x=0\nfor(;;){break}\ndo x++;while(x<9)\nreturn x\n",
    'const é = 1, $a = { get b() { return 2 }, async *c() {} }; return é + $a.b': "const é=1,$a={get b(){return 2},async*c(){}};return é+$a.b\n",
}
UNSURE = ['if (a) /b/.test("c")', 'x = {} /b/ 1', '"open', "`${a", "/* open"]
STYLES = {
    "a :hover , b { color : red ; margin : 0 auto; }  /* so */\n": "a :hover,b{color :red;margin :0 auto}\n",
    "@media (min-width: 1px) and (hover) { .a > b + c { width: calc(1px + 2px) !important } }": "@media (min-width:1px) and (hover){.a > b + c{width:calc(1px + 2px) !important}}\n",
    '.a::before { content: "a ; {  /* no */"; background: url(data:a;b,  c) }': '.a::before{content:"a ; {  /* no */";background:url(data:a;b,  c)}\n',
    ":root { --a: ; --b: 1px }\n/* one */ /* two */ .b { }": ":root{--a:;--b:1px}.b{}\n",
}
PAGES = {
    "<p>\n   a <!-- no\n -->b\n\n  <i>c</i>\n<pre>\n  d\n</pre>\n  <script>\n  // no\n  let a = 1;\n</script>\n": "<p>\na b\n<i>c</i>\n<pre>\n  d\n</pre>\n<script>\nlet a=1;\n</script>\n",
}
AFTER = ("{", ",", ";", "(", "[")


def same(before, after):
    """Of two scripts."""
    a, b = list(pack.spaced(before)), list(pack.spaced(after, True))
    assert [it[1:] for it in a] == [it[1:] for it in b], next((x, y) for x, y in zip(a, b) if x[1:] != y[1:])
    for n, (x, y) in enumerate(zip(a, b)):
        if n: assert (y[0] == "\n") == (x[0] == "\n" and a[n - 1][2] not in AFTER and x[2] != "}"), (x, y)


def main():
    for made, all in ((pack.script, SCRIPTS), (pack.style, STYLES), (pack.page, PAGES)):
        for before, after in all.items(): assert made(before) == after, (before, made(before))
    for it in UNSURE:
        try: pack.script(it)
        except (pack.Unsure, IndexError): continue
        raise AssertionError(f"nobody can tell what this is: {it}")

    files = {it: open(it, encoding="utf-8").read() for it in sorted(glob.glob(WEB + "/*.*")) if it.endswith((".js", ".css", ".html"))}
    small = {}
    for path, text in files.items():
        name, small[path] = os.path.basename(path), pack.smaller(path, text)
        make = {".js": pack.script, ".css": pack.style, ".html": pack.page}[os.path.splitext(path)[1]]
        # None of ours is written so that it can't be told.
        assert small[path] == make(text) and len(small[path]) < len(text), name
        if path.endswith(".js"): same(text, small[path])
        elif path.endswith(".html"):
            for a, b in zip(*(re.findall(r"(?s)<script>(.*?)</script>", it) for it in (text, small[path]))): same(a, b)
            bare = lambda it: re.sub(r"\s+", " ", re.sub(r"(?s)<!--.*?-->|<script>.*?</script>", " ", it)).replace("> <", "><")
            assert bare(text) == bare(small[path]), name
        else:
            bare = lambda it: re.sub(r"\s|;(?=\s*\})", "", re.sub(r"(?s)/\*.*?\*/", "", it))
            assert bare(text) == bare(small[path]), name

    # What they do, and that each whole file is a script at all.
    run = "const said = f => { try { return JSON.stringify(new Function(f)()); } catch (error) { return String(error); } };"
    pairs = json.dumps([[it, SCRIPTS[it]] for it in SCRIPTS])
    whole = json.dumps([it for path, it in small.items() if path.endswith(".js")])
    out = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-"], input=f"{run} JSON.stringify([{pairs}.map(it => it.map(said)), {whole}.map(it => {{ new Function(it); return 1; }})])",
                         stdout=subprocess.PIPE, check=True, encoding="utf-8").stdout
    pairs, whole = json.loads(out)
    for (before, after), text in zip(pairs, SCRIPTS): assert before == after and "Error" not in before, (text, before, after)
    print(f"{len(files)} files of the page say the same: {sum(map(len, files.values()))} letters, {sum(map(len, small.values()))} of them left")


if __name__ == "__main__": main()
