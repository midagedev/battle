#!/usr/bin/env python3
"""site.py [FOLDER]          makes the web site out of docs/site into out/site: a page for each language that is offered.
site.py draft [FOLDER]    the same with every language that has a file of words, into out/site-draft. What isn't translated yet is in English. Not to be published.
site.py words [LANG...]   brings docs/site/words/*.txt in line with the page: what is new stands there empty, what is gone is dropped and said. LANG begins a file.
site.py look [LANG...]    makes the draft, opens each page in four widths, light and dark, says which words don't fit, and leaves pictures in out/site-look.
site.py card [LANG...]    draws what a link to the site shows, docs/pictures/card-LANG.png, out of docs/site/card.html.
The last two need a playwright-core: PLAYWRIGHT=its folder.

page.html is the only frame, and has the English in it: [[English]], or [[English|a note for whoever translates it]]. The files are as tools/words.py has them, and the English is the key.
In the words, <a zip>…</a> is a link of `links` below and {film} a value of `values`. <br>, <wbr> (where a heading in Japanese or Chinese may break), &shy; and <small> are the translator's own. To offer a language: its file is full, its card is drawn, and `offered` has it.
The pictures are those of the README; NAME-LANG-light goes before NAME-light, and .webp before .png. Nothing is fetched from elsewhere but Cloudflare's script that counts visits.
The download is always that of the latest release, so a new one changes nothing here. The branch gh-pages has what is served."""
import collections, hashlib, html, json, os, pathlib, re, shutil, struct, subprocess, sys
import words

here = pathlib.Path(__file__).resolve().parent.parent
site, pictures = here / "docs/site", here / "docs/pictures"
folder = pathlib.Path(os.environ.get("WORDS") or site / "words")
words.WORDS = str(folder)

# ---- What changes: the languages, the numbers, where things are.

offered = ("en", "ko", "zh-Hans", "zh-Hant", "de", "fr", "pt-BR", "ja", "es")
app_speaks = offered  # the languages of the app that is released, for search engines

# In the order of the app. Its page, its name in itself, that name for those who show links, how it writes 0.5 and 1,068, what offers this page to
# who reads it, how that is closed, and what is said while the app doesn't speak it yet.
Language = collections.namedtuple("Language", "page name locale point thousands offer close waits")
languages = {
    "en": Language("", "English", "en_US", ".", ",", "This page in English", "Close", ""),
    "ko": Language("ko.html", "한국어", "ko_KR", ".", ",", "이 페이지를 한국어로 보기", "닫기", ""),
    "ja": Language("ja.html", "日本語", "ja_JP", ".", ",", "このページを日本語で読む", "閉じる", "アプリの表示はまだ英語と韓国語だけです。日本語は次のバージョンから使えます。"),
    "zh-Hans": Language("zh-hans.html", "简体中文", "zh_CN", ".", ",", "用简体中文阅读本页", "关闭", "应用界面目前只有英语和韩语，简体中文将在下个版本加入。"),
    "zh-Hant": Language("zh-hant.html", "繁體中文", "zh_TW", ".", ",", "以繁體中文閱讀此頁", "關閉", "App 介面目前只有英文和韓文，繁體中文會在下個版本加入。"),
    "de": Language("de.html", "Deutsch", "de_DE", ",", ".", "Diese Seite auf Deutsch lesen", "Schließen", "Die App selbst gibt es bisher auf Englisch und Koreanisch. Deutsch kommt mit der nächsten Version."),
    "fr": Language("fr.html", "Français", "fr_FR", ",", "\u202f", "Lire cette page en français", "Fermer", "L’app elle-même est pour l’instant en anglais et en coréen. Le français arrive avec la prochaine version."),
    "es": Language("es.html", "Español", "es_ES", ",", "", "Leer esta página en español", "Cerrar", "La app está por ahora en inglés y en coreano. El español llega con la próxima versión."),  # four digits stand together in Spanish
    "pt-BR": Language("pt-br.html", "Português", "pt_BR", ",", ".", "Ler esta página em português", "Fechar", "Por enquanto, o app só está em inglês e coreano. O português chega na próxima versão."),
}
base, repo = "https://battle.midagedev.com/", "https://github.com/midagedev/battle"
values = {"base": base, "repo": repo, "dmg": f"{repo}/releases/latest/download/battle-arm64.dmg", "store": "https://apps.microsoft.com/detail/9PHC78HS7F56",
          "size": "5", "memory": "135", "film": "0.4.1",  # megabytes to download, megabytes with ten sessions, and the release that the film is of
          "count": """<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "27877b3e6db142c3aaf9a6e613544e0f"}'></script>"""}
docs = f"{repo}/blob/main"
links = {"zip": f"{repo}/releases/latest/download/battle-windows-x64.zip", "star": repo, "changes": f"{docs}/CHANGELOG.md", "compare": f"{docs}/docs/COMPARE.md", "film": "pictures/film-{{film}}.mp4", "sends": f"{docs}/README.md#what-it-sends", "sends ko": f"{docs}/README.ko.md#밖으로-보내는-것",
         "guide": f"{docs}/docs/INSTALL.md#on-windows", "guide ko": f"{docs}/docs/INSTALL.md#windows에서",
         "attention": "attention/", "tailscale": "https://tailscale.com",
         "yeoul": "https://github.com/midagedev/yeoul", "tarae": "https://github.com/midagedev/tarae"}

# ---- The words, in the files that tools/words.py knows. Here it is only said which words there are.

page, card = (site / "page.html").read_text(), (site / "card.html").read_text()
marked = re.compile(r"\[\[(.+?)(?:\|([^\]|]+))?\]\]", re.S)
row, rare = "a row of the list at the left: ", "read aloud, not seen"
# What stands before the words in the frame, what they are then, and how much room there is.
kinds = (("data-name=", row + "its name", 15), ("data-asks=", row + "what a visitor asks. Also the line above the heading", 36), ("data-says=", row + "the answer in short, once it was read", 36), ("data-kind=", row + "what it wants", 12), ("{{rows ", row + "what it wants", 12),
         ("data-some=", "above the list", 18), ("data-none=", "above the list", 18), ("data-copy=", "a request to an agent, that is copied", 0), ("data-done=", "on the button, for a moment", 10), ("content=", "for search engines, and beside a link", 0), ("aria-label=", rare, 0), ("{{languages ", rare, 0), ("{{pic ", rare + ": what the picture shows", 0), ("{{clip ", rare + ": what the short film shows", 0),
         ("<title>", "the title of the page", 0), ("☆</span>", "a button beside the languages", 18), ("</a><span>", "small print", 0), ('class="button', "a button", 22), ("<em", "a button", 10), ("<li", "an answer to choose", 36), ("<code>", "in small letters beside an answer", 0), ("<h1", "the first heading. Also on the card of a link", 0), ("<h2", "a heading", 0),
         ("<dt", "under a large number, or before a line", 0), ("<dd", "after a large number, or a line about one thing", 0), ("{{bars ", "after a number", 0), ('class="small"', "small print", 0))

def texts():
    """Each English of the page and of the card, and for whoever translates it what it is and how much room it has: that is read off the frame."""
    all, notes = {}, {}
    for text, name in ((page, "page"), (card, "card")):
        for it in marked.finditer(text):
            before = text[text.rfind("\n", 0, it.start()) + 1:it.start()]
            inside = before.rfind("<") > before.rfind(">")  # an attribute, or what a tag holds
            _, kind, most = max(((before.rfind(mark), kind, most) for mark, kind, most in kinds if mark in before and (mark[-1] == "=") == inside), default=(0, "", 0))
            part = re.findall(r'<(?:section|header) id="(\w+)"|<(footer)>', text[:it.start()])
            one = words.Text([it[1]])
            one, note = all.setdefault(one.id, one), notes.setdefault(one.id, {})
            where = f"{name}.html" + (f"#{''.join(part[-1])}" if part else "")
            if where not in one.places: one.places.append(where)
            said = ": ".join(filter(None, (kind, it[2])))
            if said and said not in note.get("note", ""): note["note"] = "; ".join(filter(None, (note.get("note"), said)))
            if most: note["most"] = str(min(most, int(note.get("most", most))))
    return all, notes

def lost(lang, english, said):
    """What a translation must have kept, or None. The values, the forms and the room are for tools/words.py to see to."""
    def kept(text): return sorted(it for it in re.findall(r"</?[^>]+>", text) if not re.fullmatch(r"</?(br|wbr|small|i)>", it))
    if kept(english) != kept(said): return f"has {' '.join(kept(said)) or 'nothing'} where the English has {' '.join(kept(english)) or 'nothing'}"
    if '"' in said: return 'has a straight ", which would end the attribute that it stands in'
    # Japanese and Chinese have no space beside their letters, also not beside Latin ones: the browser sets those apart.
    if lang[:2] in ("ja", "zh"):
        found = re.search(r".{0,12}(?:[぀-ヿ一-鿿、。，「」（）] +\S|[^\s？！] +[぀-ヿ一-鿿「（]).{0,12}", re.sub(r"<[^>]+>", "", said))
        if found: return f"has a space beside its letters: {found[0]}"

def said_in(lang, draft):
    """How everything is said in a language, by its English: each with its forms."""
    if lang == "en": return {}
    all, notes = texts()
    book = words.Book(lang)
    faults = list(words.faults(book, all, notes))
    for it in all.values():
        faults += [f"“{it.english[:50]}”: {fault}" for form in book.of(it).values() if (fault := lost(lang, it.english, form))]
        if not book.of(it) and not draft: faults.append(f"“{it.english[:70]}” isn't translated")
    if faults and not draft: sys.exit(f"site.py: {folder / lang}.txt:\n  " + "\n  ".join(faults))
    for it in faults: print(f"{lang}: {it}")
    return {it.english: book.of(it) for it in all.values()}

def in_language(text, lang, said):
    def one(it):
        forms = said.get(it[1]) or {"other": it[1]}
        # Where a number changes the words, the script chooses, so the attribute has some beside it.
        return forms["other"] + "".join(f'" data-{form}="{had}' for form, had in forms.items() if form != "other")
    return re.sub(r"<a (\w+)>", lambda it: f'<a href="{links.get(f"{it[1]} {lang}") or links[it[1]]}">', marked.sub(one, text))

# ---- The parts of a page that are made.

def number(text, lang): return text.translate({ord("."): languages[lang].point, ord(","): languages[lang].thousands})

def bars(unit, rows, lang):
    rows = [it.rsplit(" ", 1) for it in rows.split(", ")]
    most, last = max(int(it) for _, it in rows), rows[-1][0]
    return f'<dl class="bars" style="--most:{most}">\n    ' + "\n    ".join(
        f'<div{" class=\"own\"" if name == "battle" else ""}><dt>{name}</dt><dd style="--n:{n}">{number(f"{int(n):,}", lang)}{f" {unit}" if name == last else ""}</dd></div>' for name, n in rows) + "\n  </dl>"

def drawn(name, look, lang):
    """The picture in this language, or else the English one, which has a language in its name only where the README has none of it."""
    return theirs(name, f"-{look}.webp", lang) or theirs(name, f"-{look}.png", lang)

def size(it):
    """How wide and high a picture is. Without loss, a WebP has both in 28 bits."""
    had = it.read_bytes()[:32]
    if it.suffix == ".png": return struct.unpack(">II", had[16:24])
    if had[12:16] != b"VP8L": sys.exit(f"site.py: {it.name} isn't without loss: tools/pictures.sh")
    both = int.from_bytes(had[21:25], "little")
    return (both & 0x3fff) + 1, (both >> 14 & 0x3fff) + 1

def theirs(name, rest, lang): return next((it for it in (pictures / f"{name}{of}{rest}" for of in (f"-{lang}", "-en", "")) if it.exists()), None)

PHONE = "(max-width:600px)"

def picture(name, how, alt, lang, out):
    """Where there is a NAME-phone, a phone gets that: the same thing in a window as narrow as the phone is, so that it can be read."""
    files = {look: drawn(name, look, lang) for look in ("light", "dark")}
    near = {look: it for look in files if (it := drawn(f"{name}-phone", look, lang))}
    for it in (*files.values(), *near.values()): shutil.copy(it, out / "pictures")
    width, height = size(files["light"])
    dark = "(prefers-color-scheme: dark)"
    others = [(f"{PHONE} and {dark}", near["dark"]), (PHONE, near["light"])] if len(near) == 2 else []
    sources = "".join(f'<source media="{when}" srcset="pictures/{it.name}">' for when, it in [*others, (dark, files["dark"])])
    return (f'<figure class="{how}"><picture>{sources}'
            f'<img src="pictures/{files["light"].name}" width="{width}" height="{height}" {"fetchpriority=\"high\" " if how == "wide" else "loading=\"lazy\" "}alt="{alt}"></picture></figure>')

def clip(name, still, alt, lang, out):
    """A short film without sound: site.js plays it while it is seen, and a press stops it. Until there is one, a picture. A phone gets NAME-phone, if there is one.
    The first picture lies behind it, as a `poster` would be the same on a phone."""
    film = theirs(name, ".mp4", lang)
    if not film: return picture(still, "clip", alt, lang, out)
    near = theirs(f"{name}-phone", ".mp4", lang) or film
    for it in {film, near}:
        for file in (it, it.with_suffix(".webp")): shutil.copy(file, out / "pictures")
    return (f'<video class="clip" muted loop playsinline preload="none" style="--wide:url(pictures/{film.stem}.webp);--phone:url(pictures/{near.stem}.webp)" role="button" tabindex="0" aria-label="{alt}">'
            f'<source media="(min-width:601px)" src="pictures/{film.name}" type="video/mp4"><source src="pictures/{near.name}" type="video/mp4"></video>')

def switch(label, lang, made):
    """Each language by its own name. Nobody is sent elsewhere by themselves. Between two a link is enough."""
    def link(to): return f'<a href="{languages[to].page or "./"}" lang="{to}" hreflang="{to}">{languages[to].name}</a>'
    others = [it for it in made if it != lang]
    if len(others) < 2: return "".join(map(link, others))
    return (f'<details><summary aria-label="{label}: {languages[lang].name}">{languages[lang].name}</summary><span>'
            + "".join(f'<b aria-current="true">{languages[it].name}</b>' if it == lang else link(it) for it in made) + "</span></details>")

def tongues(lang, made):
    """What offers the page in the reader's own language. It is only shown by the script, to who hasn't chosen one; nobody is sent elsewhere."""
    all = {it: [languages[it].page or "./", languages[it].offer, languages[it].close] for it in made if it != lang}
    return html.escape(json.dumps(all, ensure_ascii=False, separators=(",", ":")))

def plain(text, lang):
    """Without its marks. Where a line was broken there is a space, but not in Japanese and Chinese."""
    text = re.sub(r"<br>", "" if lang[:2] in ("ja", "zh") else " ", text)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&shy;", "", text))).strip()

def parts(text): return re.finditer(r'<section id="(\w+)" data-name="(.*?)" data-asks="(.*?)" data-says="(.*?)"(?: data-kind="(.*?)")?>(.*?)</section>', text, re.S)

def rows(text, question):
    """The list is made of the parts themselves: what each asks, and once it is read what it says."""
    return "\n  ".join(f'<a class="row" href="#{name}"><b>{title}</b><i>{kind or question}</i><span class="asks">{asks}</span><span class="says">{says}</span></a>' for name, title, asks, says, kind, _ in (it.groups() for it in parts(text)))

def facts(text, lang, card):
    """For search engines the same, as questions."""
    asked = [{"@type": "Question", "name": it[3], "acceptedAnswer": {"@type": "Answer", "text": " ".join(plain(it, lang) for it in re.findall(r"<h2.*?</h2>|<p>.*?</p>", it[6], re.S))}} for it in parts(text) if it[1] != "install"]
    app = {"@type": "SoftwareApplication", "name": "battle", "applicationCategory": "DeveloperApplication", "operatingSystem": "macOS 15, Windows 11", "url": base,
           "description": plain(re.search(r'name="description" content="(.*?)"', text)[1], lang), "image": base + card, "screenshot": base + "pictures/waiting-light.webp",
           "author": {"@type": "Person", "name": "midagedev", "url": "https://github.com/midagedev"}, "sameAs": repo, "inLanguage": app_speaks, "downloadUrl": values["dmg"], "license": "https://opensource.org/license/mit", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    return json.dumps({"@context": "https://schema.org", "@graph": [{"@type": "WebSite", "name": "battle", "url": base}, app, {"@type": "FAQPage", "inLanguage": lang, "mainEntity": asked}]}, ensure_ascii=False).replace("<", "\\u003c")

def style(lang):
    """A line that begins with :lang(…) goes only to the pages in it, and what explains goes to none."""
    lines = re.sub(r"/\*.*?\*/\n?", "", (site / "site.css").read_text(), flags=re.S).split("\n")
    def ours(line):
        only = re.findall(r":lang\(([\w-]+)\)", line.split(" ")[0]) if line.startswith((":lang", ":is(:lang")) else []
        return line and (not only or any(f"{lang}-".startswith(f"{it}-") for it in only))
    return "\n".join(filter(ours, lines))

def make(lang, made, out, draft):
    text, own = in_language(page, lang, said_in(lang, draft)), languages[lang]
    # Whoever shows links keeps a picture by its address for days, so another picture has another one.
    seen = pictures / f"card-{lang}.png"
    if not seen.exists():
        if not draft: sys.exit(f"site.py: no card in {own.name}: tools/site.py card {lang}")
        seen = pictures / "card-en.png"
    shown = f"{seen.stem}-{hashlib.sha256(seen.read_bytes()).hexdigest()[:8]}.png"
    shutil.copy(seen, out / shown)
    has = values | {"lang": lang, "tongues": tongues(lang, made), "waits": "" if lang in app_speaks else f'<p class="small">{own.waits}</p>', "locale": own.locale, "here": base + own.page, "card": shown,
                    "alternates": "\n".join(f'<link rel="alternate" hreflang="{it}" href="{base}{to}">' for it, to in alternates(made))}
    text = re.sub(r"\{\{(\w+)\}\}|\{(film)\}", lambda it: has.get(it[1] or it[2], it[0]), text)
    text = re.sub(r"\{\{n ([\d.,]+)\}\}", lambda it: number(it[1], lang), text)
    text = re.sub(r"\{\{bars (.*?): (.*?)\}\}", lambda it: bars(it[1], it[2], lang), text)
    text = re.sub(r"\{\{pic (\w+) (\w+) (.*?)\}\}", lambda it: picture(*it.groups(), lang, out), text)
    text = re.sub(r"\{\{clip ([\w-]+) ([\w-]+) (.*?)\}\}", lambda it: clip(*it.groups(), lang, out), text)
    text = re.sub(r"\{\{languages (.*?)\}\}", lambda it: switch(it[1], lang, made), text)
    told = facts(text, lang, shown)
    # The question stands before its answer, also for those who never look at the list.
    text = re.sub(r'(data-asks="([^"]*)"[^>]*>.*?<h2(?: class="ask")?>)', lambda it: it[0] if 'class="ask"' in it[0] else f"{it[1]}<small>{it[2]}</small> ", text, flags=re.S)
    text = re.sub(r"\{\{rows (.*?)\}\}", lambda it: rows(text, it[1]), text)
    # What only this file reads doesn't travel.
    text = re.sub(r'(<section id="\w+")[^>]*', r"\1", text)
    text = re.sub(r"\n\s+", "\n", text)
    last = {"facts": told, "css": style(lang), "js": re.sub(r"^\s*//.*\n", "", (site / "site.js").read_text(), flags=re.M)}
    text = re.sub(r"\{\{(\w+)\}\}", lambda it: last[it[1]], text)
    (out / (own.page or "index.html")).write_text(text)

def alternates(made): return [(it, languages[it].page) for it in made] + [("x-default", "")]

def build(out, made, draft=False):
    if out.exists(): shutil.rmtree(out)
    (out / "pictures").mkdir(parents=True)
    for lang in made: make(lang, made, out, draft)
    shutil.copy(pictures / "social.png", out)  # what the first two days of links have
    shutil.copy(here / "src/phone/web/icon.png", out)
    for it in ("mp4", "webp"): shutil.copy(pictures / f"film-{values['film']}.{it}", out / "pictures")
    # For search engines: every page, and each language beside the others. The article is in Korean alone, and on the branch already (tools/article.py).
    beside = "".join(f'<xhtml:link rel="alternate" hreflang="{it}" href="{base}{to}"/>' for it, to in alternates(made))
    urls = "".join(f"<url><loc>{base}{it}</loc>{to}</url>\n" for it, to in [(languages[it].page, beside) for it in made] + [("attention/", "")])
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n")
    # GitHub Pages has one such page for all addresses, so it is in English and knows the way to the others.
    ways = " · ".join(f'<a href="/{languages[it].page}" lang="{it}">{"battle" if it == "en" else languages[it].name}</a>' for it in made)
    (out / "404.html").write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Not here: battle</title>
<style>{style("en")}</style><main><section><h2><small>What was here?</small> Nothing that we know of.</h2><p>{ways}</p></section></main>""")
    (out / ".nojekyll").write_text("")
    (out / "CNAME").write_text(base.split("/")[2] + "\n")  # GitHub Pages takes the address from here
    print(out, sum(it.stat().st_size for it in out.rglob("*") if it.is_file()) // 1024, "KB:", " ".join(made))

# ---- In a browser.

def browser(script, *more): return subprocess.run(["node", str(here / "tools" / script), *map(str, more)]).returncode

def cards(which):
    for lang in which:
        at = site / f".card-{lang}.html"
        at.write_text(in_language(card, lang, said_in(lang, True)).replace("{{lang}}", lang).replace("{{list}}", f"../pictures/{drawn('calls', 'dark', lang).name}"))
        try:
            if browser("site-look.js", "card", at, pictures / f"card-{lang}.png"): sys.exit(1)
        finally: at.unlink()

if __name__ == "__main__":
    what, more = (sys.argv[1], sys.argv[2:]) if sys.argv[1:2] and sys.argv[1] in ("draft", "words", "look", "card") else ("", sys.argv[1:])
    begun = [it for it in languages if it == "en" or (folder / f"{it}.txt").exists()]
    if what in ("words", "look", "card") and (unknown := set(more) - languages.keys()): sys.exit(f"site.py: no such language: {' '.join(unknown)}. There are {' '.join(languages)}")
    if what == "words":
        all, notes = texts()
        folder.mkdir(exist_ok=True)
        for it in more or begun[1:]:
            file = folder / f"{it}.txt"
            if not file.exists(): file.write_text(words.HEAD.format(code=it, name=languages[it].name))
            book = words.Book(it)
            for id, had in book.said.items():
                if id not in all and words.forms_of(had, it): print(f"{it}: gone: {had}")
            words.put(str(file), words.written(book, all, notes))
            print(f"{it}: {sum(not book.of(text) for text in all.values())} of {len(all)} to translate")
    elif what == "card": cards(more or offered)
    elif what == "look":
        out = here / "out/site-draft"
        build(out, begun, True)
        sys.exit(browser("site-look.js", "look", out, here / "out/site-look", *(languages[it].page or "index.html" for it in more or begun)))
    elif what == "draft": build(pathlib.Path(more[0]) if more else here / "out/site-draft", begun, True)
    else: build(pathlib.Path(more[0]) if more else here / "out/site", [it for it in languages if it in offered])
