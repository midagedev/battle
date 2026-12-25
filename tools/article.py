#!/usr/bin/env python3
"""article.py [OUT]: docs/ref/attention.md as one HTML file to send or to put anywhere, with its pictures inside. It is written for
a phone first. The Markdown is the only text: change it there. Only what that file uses of Markdown is known here."""
import base64
import html
import json
import os
import re
import sys

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
source = f"{here}/docs/ref/attention.md"
SITE = "https://battle.midagedev.com/attention/"  # the branch gh-pages has this file as attention/index.html, and card.png beside it
WEB = "https://github.com/midagedev/battle/blob/main/docs/"


def data(name):
    with open(f"{here}/docs/pictures/attention/{name}.png", "rb") as file:
        return "data:image/png;base64," + base64.b64encode(file.read()).decode()


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda it: f'<a href="{it[2].replace("../", WEB)}">{it[1]}</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", text)


def picture(block):
    """In the look of whoever reads: the same picture, light and dark."""
    name = re.search(r"attention/(.+?)-light\.png", block)[1]
    alt = html.escape(re.search(r'alt="(.+?)"', block)[1])
    wide = re.search(r'data-wide="(.+?)"', block)
    beside = re.search(r'data-beside="(.+?)"', block)
    dark = "(prefers-color-scheme: dark)"

    def one(name, wide=None, alt=alt):
        more = f'<source media="(min-width: 760px) and {dark}" srcset="{data(wide + "-dark")}"><source media="(min-width: 760px)" srcset="{data(wide + "-light")}">' if wide else ""
        return f'<picture>{more}<source media="{dark}" srcset="{data(name + "-dark")}"><img src="{data(name + "-light")}" alt="{alt}"></picture>'
    if wide: return f'<figure class="wide">{one(name, wide[1])}'
    if beside: return f'<figure class="two"><div class="before">{one(beside[1], alt="집중하기 전의 같은 목록. 노란 줄이 하나 있다.")}</div>{one(name)}'
    return f'<figure class="{name}">{one(name)}'


def body(text):
    out, waits = [], False  # whether a figure waits for its caption
    for block in re.split(r"\n\s*\n", text.strip()):
        block = block.strip()
        if waits:
            waits = False
            if re.fullmatch(r"\*[^*].*\*", block):
                out.append(f"<figcaption>{inline(block[1:-1])}</figcaption></figure>")
                continue
            out.append("</figure>")
        if block.startswith("<picture"):
            out.append(picture(block))
            waits = True
        elif block.startswith("<"): out.append(block)
        elif block.startswith("# "): out.append("<h1>" + " ".join(f"<span>{it}</span>" for it in re.split(r"(?<=,) ", inline(block[2:]))) + "</h1>")
        elif block.startswith("## "):
            number = re.match(r"## (\d+)\. (.+)", block)
            out.append(f'<h2><span>{number[1]}</span>{inline(number[2])}</h2>' if number else f"<h2>{inline(block[3:])}</h2>")
        elif block.startswith("- "): out.append("<ul>" + "".join(f"<li>{inline(it[2:])}</li>" for it in block.split("\n")) + "</ul>")
        elif block.startswith("1. "): out.append("<ol>" + "".join(f"<li>{inline(it.split('. ', 1)[1])}</li>" for it in block.split("\n")) + "</ol>")
        elif block.startswith("> "): out.append(f"<blockquote>{inline(block[2:])}</blockquote>")
        else:
            sure = re.match(r"\*\*(어디까지 믿을 만한가)\.\*\* (.+)", block, re.S)
            out.append(f'<aside><h3>{sure[1]}</h3><p>{inline(sure[2])}</p></aside>' if sure else f"<p>{inline(block)}</p>")
    return "\n".join(out)


STYLE = """
:root{color-scheme:light dark;--back:#fff;--soft:#f3f3f2;--fore:#1d1e20;--quiet:#63656a;--line:#dededc}
@media(prefers-color-scheme:dark){:root{--back:#1e1f21;--soft:#292a2c;--fore:#e9e9e7;--quiet:#a3a5a9;--line:#3b3c3f}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--back);color:var(--fore);font:17px/1.75 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo",Pretendard,"Noto Sans KR","Malgun Gothic",sans-serif;word-break:keep-all;overflow-wrap:anywhere}
main{max-width:640px;margin:0 auto;padding:56px 22px 96px}
h1{font-size:clamp(32px,9vw,52px);line-height:1.2;letter-spacing:-.03em;margin:0 0 28px;text-wrap:balance}
h1 span,main p a{white-space:nowrap}h1 span{display:inline-block}
h2{font-size:clamp(23px,6vw,29px);line-height:1.35;letter-spacing:-.02em;margin:88px 0 18px;text-wrap:balance}
h2 span{display:block;font-size:15px;font-weight:500;letter-spacing:0;color:var(--quiet);margin-bottom:4px}
h1+p{font-size:19px;line-height:1.7}
p,ul,ol{margin:0 0 20px}
ul{padding-left:1.15em}ol{padding-left:1.4em}li{margin:0 0 8px}li::marker{color:var(--quiet)}
a{color:inherit;text-decoration-color:var(--quiet);text-decoration-thickness:1px;text-underline-offset:3px}
code{font:.88em ui-monospace,Menlo,monospace}
figure{margin:36px 0}
figure img{display:block;width:100%;height:auto;border-radius:12px;border:1px solid var(--line)}
figcaption{margin-top:12px;font-size:14.5px;line-height:1.6;color:var(--quiet)}
figure.two .before{display:none}
aside{margin:28px 0 20px;padding:18px 20px;background:var(--soft);border-radius:12px;font-size:15.5px;line-height:1.7}
aside h3{margin:0 0 4px;font-size:14.5px;color:var(--quiet);font-weight:600}
aside p{margin:0}
blockquote{margin:0 0 14px;padding:16px 20px;background:var(--soft);border-radius:12px}
blockquote a{font-size:14.5px;color:var(--quiet)}
blockquote+p{margin-top:28px}
details{font-size:14px;line-height:1.6;color:var(--quiet)}
summary{cursor:pointer;padding:12px 0;font-size:15.5px;color:var(--fore)}
details ul{list-style:none;padding:0}details strong{display:inline-block;min-width:1.9em;font-weight:500}details em{font-style:normal;opacity:.8}
@media(min-width:760px){main{padding-top:104px}
figure.wide{width:min(1080px,calc(100vw - 64px));margin:52px 0 52px 50%;transform:translateX(-50%)}figure.wide figcaption{text-align:center}
figure.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure.two .before{display:block}figure.two figcaption{grid-column:1/-1;margin-top:-4px}
figure.rest,figure.back,figure.close{max-width:500px}figure.close img{border:0}}
"""

with open(source, encoding="utf-8") as file: text = file.read()
title = re.match(r"# (.+)", text)[1]
page = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="주의와 끼어듦, ADHD 연구를 읽고 battle의 화면을 정한 이야기">
<link rel="canonical" href="{SITE}"><meta property="og:type" content="article"><meta property="og:url" content="{SITE}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="주의와 끼어듦, ADHD 연구를 읽고 battle의 화면을 정한 이야기">
<meta property="og:image" content="{SITE}card.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta property="og:site_name" content="battle"><meta property="og:locale" content="ko_KR"><link rel="icon" href="/icon.png">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": title, "inLanguage": "ko", "url": SITE, "image": SITE + "card.png", "author": {"@type": "Person", "name": "midagedev", "url": "https://github.com/midagedev"}, "isPartOf": {"@type": "WebSite", "name": "battle", "url": "https://battle.midagedev.com/"}}, ensure_ascii=False)}</script>
<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "27877b3e6db142c3aaf9a6e613544e0f"}}'></script>
<style>{STYLE}</style></head><body><main>
{body(text)}
<p><a href="/ko.html">battle은 어떤 앱인가</a></p>
</main></body></html>
"""
out = sys.argv[1] if len(sys.argv) > 1 else f"{here}/out/attention.html"
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
with open(out, "w", encoding="utf-8") as file: file.write(page)
print(f"{out} {len(page.encode()) // 1024} KB")
