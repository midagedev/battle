#!/usr/bin/env python3
"""site.py card       draws what a link to the site shows, docs/pictures/card-en.png and card-ko.png, out of docs/site/card.html. PLAYWRIGHT=the folder of a playwright-core.
site.py [FOLDER]   makes the web site out of docs/site into out/site: index.html in English and ko.html in Korean.

page.html has both languages beside each other, [[English||한국어]], so that neither is forgotten. The pictures are those of the README.
Nothing is fetched from elsewhere but Cloudflare's script that counts visits. The download is always that of the latest release, so a new one changes nothing here. The branch gh-pages has what is served."""
import hashlib, html, json, pathlib, re, shutil, subprocess, sys

here = pathlib.Path(__file__).resolve().parent.parent
site, pictures = here / "docs/site", here / "docs/pictures"
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here / "out/site"
repo = "https://github.com/midagedev/battle"
values = {"base": "https://battle.midagedev.com/", "repo": repo, "dmg": f"{repo}/releases/latest/download/battle-arm64.dmg", "zip": f"{repo}/releases/latest/download/battle-windows-x64.zip",
          "store": "https://apps.microsoft.com/detail/9PHC78HS7F56",
          "count": """<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "27877b3e6db142c3aaf9a6e613544e0f"}'></script>""",
          "css": (site / "site.css").read_text(), "js": (site / "site.js").read_text()}

def in_language(text, n):
    def said(found):
        both = found[1].split("||")
        if len(both) != 2: sys.exit(f"site.py: not in two languages: {found[0][:80]}")
        return both[n]
    return re.sub(r"\[\[(.*?)\]\]", said, text, flags=re.S)

if sys.argv[1:] == ["card"]:
    for n, name in enumerate(("en", "ko")):
        at = site / f".card-{name}.html"
        at.write_text(in_language((site / "card.html").read_text(), n))
        try: subprocess.run(["node", "-e", """const [, at, to] = process.argv, { chromium } = require(process.env.PLAYWRIGHT || "playwright-core");
(async () => { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 630 } }); await p.goto("file://" + at); await p.screenshot({ path: to }); await b.close(); })()""", str(at), str(pictures / f"card-{name}.png")], check=True)
        finally: at.unlink()
    sys.exit()
if out.exists(): shutil.rmtree(out)
(out / "pictures").mkdir(parents=True)

def plain(text): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))).replace(" .", ".").strip()

def rows(text):
    """The list is made of the parts themselves: what each asks, and once it is read what it says. For search engines the same, as questions."""
    made, asked = [], []
    for it in re.finditer(r'<section id="(\w+)" data-name="(.*?)" data-asks="(.*?)" data-says="(.*?)"(?: data-kind="(.*?)")?>(.*?)</section>', text, re.S):
        name, title, asks, says, kind, inside = it.groups()
        made.append(f'<a class="row" href="#{name}"><b>{title}</b><i>{kind or ("답" if '<html lang="ko">' in text else "question")}</i><span class="asks">{asks}</span><span class="says">{says}</span></a>')
        if name != "install":
            words = " ".join(plain(it) for it in re.findall(r"<h2.*?</h2>|<p>.*?</p>", re.sub(r"<small>.*?</small>", "", inside), re.S))
            asked.append({"@type": "Question", "name": asks, "acceptedAnswer": {"@type": "Answer", "text": words}})
    app = {"@type": "SoftwareApplication", "name": "battle", "applicationCategory": "DeveloperApplication", "operatingSystem": "macOS 15, Windows 11", "url": values["base"],
           "description": plain(re.search(r'name="description" content="(.*?)"', text)[1]), "image": values["base"] + values["card"], "screenshot": values["base"] + "pictures/waiting-light.png",
           "author": {"@type": "Person", "name": "midagedev", "url": "https://github.com/midagedev"}, "sameAs": repo, "inLanguage": ["en", "ko"], "downloadUrl": values["dmg"], "license": "https://opensource.org/license/mit", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    return "\n  ".join(made), json.dumps({"@context": "https://schema.org", "@graph": [{"@type": "WebSite", "name": "battle", "url": values["base"]}, app, {"@type": "FAQPage", "mainEntity": asked}]}, ensure_ascii=False).replace("<", "\\u003c")

def picture(found):
    name, how, width, height, words = found.groups()
    for look in ("light", "dark"): shutil.copy(pictures / f"{name}-{look}.png", out / "pictures")
    return (f'<figure class="{how}"><picture><source media="(prefers-color-scheme: dark)" srcset="pictures/{name}-dark.png">'
            f'<img src="pictures/{name}-light.png" width="{width}" height="{height}" {'fetchpriority="high" ' if how == "wide" else 'loading="lazy" '}alt="{words}"></picture></figure>')

page = (site / "page.html").read_text()
for n, name in enumerate(("index.html", "ko.html")):
    text = in_language(page, n)
    # Whoever shows links keeps a picture by its address for days, so another picture has another one.
    card = pictures / f"card-{('en', 'ko')[n]}.png"
    values["card"] = f"card-{('en', 'ko')[n]}-{hashlib.sha256(card.read_bytes()).hexdigest()[:8]}.png"
    shutil.copy(card, out / values["card"])
    text = re.sub(r"\{\{pic ([\w-]+) (\w+) (\d+) (\d+) (.*?)\}\}", picture, text)
    # The question stands before its answer, also for those who never look at the list.
    text = re.sub(r'(data-asks="([^"]*)"[^>]*>.*?<h2(?: class="large")?>)', r"\1<small>\2</small> ", text, flags=re.S)
    values["rows"], values["facts"] = rows(text)
    text = re.sub(r"\{\{(\w+)\}\}", lambda it: values[it[1]], text)
    (out / name).write_text(text)
shutil.copy(pictures / "social.png", out)  # what the first two days of links have
shutil.copy(here / "src/phone/web/icon.png", out)
for it in pictures.glob("film-*"): shutil.copy(it, out / "pictures")
# For search engines: every page, and each language beside the other. The article is on the branch already (tools/article.py).
base = values["base"]
both = "".join(f'<xhtml:link rel="alternate" hreflang="{it}" href="{base}{to}"/>' for it, to in (("en", ""), ("ko", "ko.html"), ("x-default", "")))
urls = "".join(f"<url><loc>{base}{it}</loc>{both if it != 'attention/' else ''}</url>\n" for it in ("", "ko.html", "attention/"))
(out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n")
(out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n")
(out / "404.html").write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Not here: battle</title>
<style>{values["css"]}</style><main><section><h2><small>What was here?</small> Nothing that we know of.</h2><p><a href="/">battle</a> · <a href="/ko.html">한국어</a></p></section></main>""")
(out / ".nojekyll").write_text("")
(out / "CNAME").write_text(values["base"].split("/")[2] + "\n")  # GitHub Pages takes the address from here
print(out, sum(it.stat().st_size for it in out.rglob("*") if it.is_file()) // 1024, "KB")
