#!/usr/bin/env python3
"""words.py: what battle says, in the languages that people read. The code has the English, and `words/<language>.txt` has the others.

  tools/words.py sync [LANGUAGE]     brings the files in step with the code: new texts come in empty, gone ones go, and what is translated stays
  tools/words.py check [--all]       fails if a file isn't in step, a translation lost a value or a form, or Korean lacks one. --all: or any language
  tools/words.py left                how many texts each language still lacks
  tools/words.py todo LANGUAGE       those texts, to translate them
  tools/words.py find WORD...        the texts with all of these words in them, in every language
  tools/words.py new LANGUAGE NAME   begins a language, such as `new it Italiano`
  tools/words.py pack OUT [--made-up] [--windows]  the one file that battle reads, for the languages there are. With --made-up also one that is
                                     at least as wide as each of them and has other letters (en-XA), which shows what isn't translated and what doesn't fit.
                                     --windows: for that system
  tools/words.py strings FOLDER      what macOS asks for battle, as a folder of each language for the bundle: the English is in Info.plist

A file has an entry for each text, with an empty line after it:

  in: src/menu.rt src/sidebar.rt     where it is said
  for: a button                      only where the same English is two things
  note: ...                          for whoever translates it, from words/notes.txt; so is `most`
  most: 14                           how wide it may be: a letter is 1, one of Chinese, Japanese or Korean 2
  en: Remove “{name}”?
  ko: ‘{name}’ 항목을 뺄까요?

Only the last line is the translator's, and an empty one is said in English. Where Windows itself has another word for it than macOS, a line
`windows: ...` behind it has the text for there. `{name}` is a value: it stays as it is, and may stand anywhere in the sentence.
`\\n` is a new line. Where a number changes the words, there is a line for each form that the language has:

  en.one: {n} file
  en.other: {n} files
  de.one: {n} Datei
  de.other: {n} Dateien

A text with {n} or {count} in it may have such lines even if its English has only one form. `many`, which French, Spanish and Portuguese have for millions,
may be left out. `was` is a translation of an older English that was nearly the same; it goes at the next sync after the new one is there.
"""
import difflib
import html
import json
import math
import os
import re
import struct
import sys
import unicodedata
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pack  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = os.path.join(HERE, "words")
CONTEXT, FORMS = "\2", "\1"
# The languages that src/words.rt knows, and the forms of a number in each, in the order that its `form` has. The first is what the code is written in.
ONE, TWO, THREE = ("other",), ("one", "other"), ("one", "many", "other")
LANGUAGES = {"en": TWO, "ko": ONE, "ja": ONE, "zh-Hans": ONE, "zh-Hant": ONE, "de": TWO, "fr": THREE, "es": THREE, "pt-BR": THREE}
MADE_UP = "en-XA"
# What every change brings along. The others follow before a release.
ALWAYS = ["ko"]
PLIST = "resources/Info.plist"
# Files with text in Korean that isn't a translation, and why. A new file has none.
KOREAN = {
    "select.rt": "the particles of Korean, which a word on the screen may have behind it",
    "options.rt": "what one may say in Korean while dictating",
    "phone/voice.rt": "the words that the recognizer is told of",
    "account.rt": "the name that the default account has in files from before, which `account::shown` never lets out",
    "words.rt": "what the languages call themselves",
    "themes.rt": "the Korean names of the themes, which one may write as well",
    "look.rt": "letters that show how a font writes Korean",
    "settings_view.rt": "letters that show how a font writes Korean",
    "pace/plain.rt": "what is sent to the agent of a person who speaks Korean, and is recognised later",
    "phone/api.rt": "a page for a phone whose language isn't known yet",
}


class Text:
    """A text of the code. `forms` has one form, or one for `one` and one for `other`."""

    def __init__(self, forms, context=""):
        self.forms, self.context, self.places = tuple(forms), context, []

    @property
    def id(self): return self.forms, self.context
    @property
    def english(self): return self.forms[-1]
    @property
    def values(self): return set(VALUE.findall(self.english))
    @property
    def key(self): return key(FORMS.join(self.forms), self.context)


VALUE = re.compile(r"\{([a-z_][a-z0-9_]*)\}")


def key(english, context=""):
    it = 0x811C9DC5
    for byte in (english + (CONTEXT + context if context else "")).encode():
        it = (it ^ byte) * 0x01000193 & 0xFFFFFFFF
    return it


# ---- What the code says

TOKEN = re.compile(r'''(?P<note>//[^\n]*|/\*.*?\*/)|b?r(?P<marks>\#*)"(?P<raw>.*?)"(?P=marks)|b?"(?P<text>(?:[^"\\]|\\.)*)"|'(?:\\u\{[^}]*\}|\\x..|\\.|[^\\'\n])'|(?P<name>\w+!?)|(?P<sign>\S)''', re.S)
# In JavaScript ' and ` hold text as well, and a / may begin a pattern.
SCRIPT = re.compile(r'''(?P<note>//[^\n]*|/\*.*?\*/)|(?P<pattern>(?<=[(,=:\[!&|?{};])\s*/(?![*/])(?:[^/\\\n\[]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*)|"(?P<text>(?:[^"\\\n]|\\.)*)"|'(?P<single>(?:[^'\\\n]|\\.)*)'|(?P<name>[\w$]+)|(?P<sign>\S)''', re.S)
SAYS = {"tr!": 1, "word!": 1, "say!": 1, "many!": 2}


def plain(text):
    """What a literal stands for."""
    def one(found):
        it = found.group(0)
        if it[1] == "u": return chr(int(re.sub(r"\W", "", it[2:]), 16))
        if it[1] == "x": return chr(int(it[2:], 16))
        return {"n": "\n", "t": "\t", "r": "\r", "0": "\0"}.get(it[1], it[1])
    return re.sub(r"\\u\{[^}]*\}|\\u[0-9a-fA-F]{4}|\\x..|\\.", one, re.sub(r"\\\n\s*", "", text))


def tokens(source, how=TOKEN):
    """(kind, value, where it begins) without comments."""
    for it in how.finditer(source):
        kind = it.lastgroup
        if kind == "note" or kind is None and how is TOKEN and it.group("raw") is None: continue
        found = it.groupdict()
        if found.get("raw") is not None: yield "text", found["raw"], it.start()
        elif found.get("text") is not None: yield "text", plain(found["text"]), it.start()
        elif found.get("single") is not None: yield "text", plain(found["single"]), it.start()
        elif found["name"]: yield "name", found["name"], it.start()
        elif found["sign"]: yield "sign", found["sign"], it.start()


def without_tests(source, name):
    if name.endswith("tests.rt"): return ""
    return re.split(r"#\[cfg\(test\)\]\n(?:pub(?:\(crate\))? )?mod \w+ \{", source)[0]


def sources():
    """The files with something to say, by their names from the top."""
    skip = set()
    with open(os.path.join(HERE, ".gitignore"), encoding="utf-8") as file:
        skip.update(line.strip().lstrip("/") for line in file if line.startswith("/src/"))
    for folder, folders, names in os.walk(os.path.join(HERE, "src")):
        folders.sort()
        for name in sorted(names):
            path = os.path.relpath(os.path.join(folder, name), HERE).replace(os.sep, "/")
            if path not in skip and path != "src/phone/web/said.js" and name.endswith((".rt", ".js", ".html")): yield path


def read(path):
    with open(os.path.join(HERE, path), encoding="utf-8") as file: return file.read()


class Wrong(Exception):
    pass


def said_in(path, source):
    """Each text that a file of Rattle says, and the names of the values that it gives."""
    all = list(tokens(without_tests(source, path)))
    line = lambda at: f"{path}:{source.count(chr(10), 0, at) + 1}"
    for n, (kind, name, at) in enumerate(all):
        if kind != "name" or name not in SAYS or n + 1 == len(all) or all[n + 1][1] not in "([{" or path == "src/words.rt": continue
        m, forms, context = n + 2, [], ""
        while len(forms) < SAYS[name]:
            if all[m][0] != "text": raise Wrong(f"{line(at)}: {name} takes a text as it is, and not {all[m][1]}")
            forms.append(all[m][1])
            m += 1
            if len(forms) < SAYS[name]: m += 1
        if all[m][1] == "as": context, m = all[m + 1][1], m + 2
        given, deep = [], 0
        while deep or all[m][1] not in ")]}":
            sign = all[m][1] if all[m][0] == "sign" else ""
            if sign in ("(", "[", "{"): deep += 1
            elif sign in (")", "]", "}"): deep -= 1
            elif sign == "," and not deep and all[m + 1][0] == "name": given.append(all[m + 1][1])
            m += 1
        text = Text(forms, context)
        wanted = set().union(*(VALUE.findall(it) for it in forms))
        if name in ("tr!", "word!"): given = []
        if name != "word!" and wanted != set(given): raise Wrong(f"{line(at)}: “{text.english}” has {sorted(wanted)}, and {sorted(given)} is given")
        if name == "many!" and (not given or {"n", "count"} & set(given) - {given[0]}): raise Wrong(f"{line(at)}: the first value of many! is the number")
        yield text, line(at)


def said_by_script(path, source):
    """`t("English")`, `t("Remove", { as: "a machine" })`, `t("{n} left", { n })`, and `many("{n} file", "{n} files", { n })`."""
    all = list(tokens(source, SCRIPT))
    line = lambda at: f"{path}:{source.count(chr(10), 0, at) + 1}"
    for n, (kind, name, at) in enumerate(all):
        if kind != "name" or name not in ("t", "many") or n + 2 >= len(all) or all[n + 1][1] != "(" or n and all[n - 1][1] in (".", "function"): continue
        if all[n + 2][0] != "text":
            if all[n + 2][1] in (")", "english", "one"): continue
            raise Wrong(f"{line(at)}: {name} takes a text as it is")
        forms, m = [all[n + 2][1]], n + 3
        if name == "many": forms, m = forms + [all[m + 1][1]], m + 2
        # `as: "a machine"` among the values, where the same English is two things.
        context, deep = "", 0
        while m < len(all) and (deep or all[m][1] != ")"):
            sign = all[m][1] if all[m][0] != "text" else ""
            if sign in ("(", "[", "{"): deep += 1
            elif sign in (")", "]", "}"): deep -= 1
            elif sign == "as" and all[m + 1][1] == ":" and all[m + 2][0] == "text": context = all[m + 2][1]
            m += 1
        yield Text(forms, context), line(at)


def said_on_page(path, source):
    """What an element with `data-t` has in it, and the attributes that it names: `data-t`, `data-t="aria-label"`, `data-t="aria-label text"`. `data-as` is the context."""
    for it in re.finditer(r'<(\w+)([^>]*?)\sdata-t(?:="([^"]*)")?([^>]*)>([^<]*)', source):
        for what in (it.group(3) or "text").split():
            found = it.group(5) if what == "text" else (re.search(rf'\b{what}="([^"]*)"', it.group(2) + it.group(4)) or [None, None])[1]
            if not found: raise Wrong(f"{path}: nothing in {it.group(0)[:80]}")
            context = re.search(r'\bdata-as="([^"]*)"', it.group(2) + it.group(4))
            yield Text([html.unescape(found)], html.unescape(context[1]) if context else ""), f"{path}:{source.count(chr(10), 0, it.start()) + 1}"


def asked(source):
    """The questions that macOS asks for battle, by the names it has for them."""
    return [(name, html.unescape(text)) for name, text in re.findall(r"<key>(\w+UsageDescription)</key>\s*<string>(.*?)</string>", source, re.S)]


def texts():
    """Every text of the code, in the order of its files, and whether a file says it wrongly."""
    all, wrong = {}, []
    def add(found, path):
        try:
            for text, line in found:
                text = all.setdefault(text.id, text)
                if path not in text.places: text.places.append(path)
        except Wrong as e: wrong.append(str(e))
    for path in sources():
        source = read(path)
        how = {".rt": said_in, ".js": said_by_script, "html": said_on_page}[path[-3:] if path[-3] == "." else path[-4:]]
        add(how(path, source), path)
    add(((Text([text]), PLIST) for _, text in asked(read(PLIST))), PLIST)
    keys = {}
    for it in all.values():
        other = keys.setdefault(it.key, it)
        if other is not it: wrong.append(f"“{it.english}” and “{other.english}” have the same number. Write one of them a little differently")
        for form in it.forms:
            if form != form.strip(" ") : wrong.append(f"{it.places[0]}: “{form}” begins or ends with a space: a translator would lose it, and what is glued together from parts can't be translated")
    return all, wrong


# ---- The files

class Entry:
    def __init__(self): self.fields = {}


def escaped(text): return text.replace("\\", "\\\\").replace("\n", "\\n")
def unescaped(text): return re.sub(r"\\(.)", lambda it: "\n" if it.group(1) == "n" else it.group(1), text)


def entries(text):
    """The blocks of a file, each with its fields."""
    for block in re.split(r"\n\s*\n", text):
        fields = {}
        for line in block.split("\n"):
            if not line.strip() or line.startswith("#"): continue
            name, colon, value = line.partition(":")
            if not colon: raise Wrong(f"this line is no field: {line[:60]}")
            fields[name.strip()] = unescaped(value.strip())
        if fields: yield fields


def forms_of(fields, code):
    """What an entry has for a language: the only form as `other`, or each."""
    if fields.get(code): return {"other": fields[code]}
    return {it[len(code) + 1:]: text for it, text in fields.items() if it.startswith(code + ".") and text}


def id_of(fields):
    found = forms_of(fields, "en")
    return tuple(found[it] for it in TWO if it in found), fields.get("for", "")


def notes():
    try: text = read("words/notes.txt")
    except FileNotFoundError: return {}
    return {id_of(it): it for it in entries(text) if "en" in it or "en.other" in it}


class Book:
    """The file of a language."""

    def __init__(self, code):
        self.code, self.path = code, os.path.join(WORDS, code + ".txt")
        with open(self.path, encoding="utf-8") as file: self.text = file.read()
        blocks = list(entries(self.text))
        if not blocks or blocks[0].get("language") != code: raise Wrong(f"words/{code}.txt has to begin with `language: {code}`")
        self.name = blocks[0].get("name", code)
        self.said = {id_of(it): it for it in blocks[1:]}
        self.double = len(self.said) != len(blocks) - 1

    def of(self, text):
        fields = self.said.get(text.id)
        return forms_of(fields, self.code) if fields else {}


    def of_windows(self, text): return self.said.get(text.id, {}).get("windows", "")


def books(): return [Book(it) for it in LANGUAGES if it != "en" and os.path.exists(os.path.join(WORDS, it + ".txt"))]


def wide(text): return sum(2 if unicodedata.east_asian_width(it) in "WF" else 1 for it in text)


def is_counted(text): return len(text.forms) == 2 or bool({"n", "count"} & text.values)


HEAD = """# battle in {name}. The code has the English, and tools/words.py makes this file of it: write only the lines that begin with `{code}`.
# What {{name}} stands for is put in while battle runs: keep it as it is, wherever the sentence needs it. An empty line is said in English.
# tools/words.py says the rest at its beginning, and `tools/words.py check` what is wrong here.
language: {code}
name: {name}
"""


def written(book, all, notes):
    """The file as it should be."""
    code, own = book.code, LANGUAGES[book.code]
    gone = {id: it for id, it in book.said.items() if id not in all and forms_of(it, code)}
    out = [HEAD.format(code=code, name=book.name)]
    for id, text in all.items():
        note, had, fields = notes.get(id, {}), book.of(text), book.said.get(id, {})
        lines = ["in: " + " ".join(text.places)]
        if text.context: lines.append("for: " + text.context)
        for it in ("note", "most"):
            if it in note: lines.append(f"{it}: {escaped(note[it])}")
        # Nearly the same English, in the same place, had a translation.
        was = {it: fields[it] for it in fields if it.startswith("was")} if not had else {}
        if not had and not was:
            near = [(difflib.SequenceMatcher(None, it[0][-1], text.english).ratio(), it) for it in gone if set(gone[it].get("in", "").split()) & set(text.places)]
            best = max(near, default=(0, None))
            if best[0] > 0.7: was = {"was": best[1][0][-1] + " = " + " / ".join(forms_of(gone[best[1]], code).values())}
        lines += [f"{it}: {escaped(value)}" for it, value in was.items()]
        if len(text.forms) == 1: lines.append("en: " + escaped(text.english))
        else: lines += [f"en.{form}: {escaped(it)}" for form, it in zip(TWO, text.forms)]
        if len(own) > 1 and (len(text.forms) == 2 or any(it != "other" for it in had)):
            lines += [f"{code}.{it}: {escaped(had.get(it, ''))}".rstrip() for it in own if it != "many" or had.get(it)]
        else: lines.append(f"{code}: {escaped(had.get('other', ''))}".rstrip())
        if had and fields.get("windows"): lines.append("windows: " + escaped(fields["windows"]))
        out.append("\n".join(lines) + "\n")
    return "\n".join(out)


def put(path, data):
    """In one step, as somebody else may be reading it. False if it was so already."""
    data = data if isinstance(data, bytes) else data.encode()
    try:
        with open(path, "rb") as file:
            if file.read() == data: return False
    except FileNotFoundError: pass
    new = f"{path}.{os.getpid()}"
    with open(new, "wb") as file: file.write(data)
    os.replace(new, path)
    return True


def faults(book, all, notes):
    """What is wrong with the translations that there are."""
    for id, text in all.items():
        had = book.of(text)
        if not had: continue
        at = f"words/{book.code}.txt: “{text.english[:60]}”"
        own = LANGUAGES[book.code]
        there = book.of_windows(text)
        if there and set(VALUE.findall(there)) != text.values: yield f"{at}: `windows` has other values than the English"
        for form, it in had.items():
            if form not in own: yield f"{at}: {book.code} has no form `{form}`, only {', '.join(own)}"
            lost, new = text.values - set(VALUE.findall(it)), set(VALUE.findall(it)) - text.values
            # The number may be said in words where there is one of it.
            if form == "one": lost -= {"n", "count"} | set(VALUE.findall(text.forms[-1])[:1])
            if lost or new: yield f"{at}: {', '.join('{' + n + '}' for n in sorted(lost or new))} {'is missing' if lost else 'is not a value of it'}"
            most = notes.get(id, {}).get("most")
            if most and wide(VALUE.sub("", it)) > int(most): yield f"{at}: {wide(VALUE.sub('', it))} wide, and there is room for {most}"
            if it.count("\n") != text.english.count("\n"): yield f"{at}: has other new lines than the English"
        if set(had) != {"other"}:
            if not is_counted(text): yield f"{at}: has forms, and no number in it"
            for form in own:
                if form not in had and form != "many": yield f"{at}: the form `{form}` is missing"
        elif len(own) > 1 and len(text.forms) == 2 and not book.said[id].get(book.code): yield f"{at}: the form `one` is missing"


def korean_alone():
    """Korean in the code that no translation has: somebody would see it whatever they read."""
    for path in sources():
        name = path[4:]
        if name.replace("win/", "") in KOREAN or path.startswith("src/phone/web/"): continue
        source = read(path)
        for kind, it, at in tokens(without_tests(source, path)):
            if kind == "text" and re.search("[\uac00-\ud7a3\u3131-\u3163]", it): yield f"{path}:{source.count(chr(10), 0, at) + 1}: “{it[:40]}” is Korean in the code. Write tr!(\"English\"), and the Korean in words/ko.txt"


# ---- What battle reads

# How wide the letters of macOS's font are at its strong weight, in thousandths of its size and rounded up. One with a sign on it is as wide as without,
# and what stands in a square of its own, as Chinese does, is as wide as the size.
WIDTHS = {300: " Iijl|", 350: "!',./:;\\‘’·", 400: "ft", 450: "()[]r{}", 500: "*-`", 550: "\"?s“”„", 600: "FJL_acekvxyz", 700: "BKPRSVYZ«»ß",
          750: "&ACDGUX", 800: "HNOQ", 850: "w", 900: "M…—", 1000: "%@Wm"}
WIDTH = {letter: wide for wide, letters in WIDTHS.items() for letter in letters}
USUAL, SQUARE, FILL = 650, 1000, 624
# How much narrower the same letters are at the plain weight, without the rounding.
PLAIN = 0.88


def width(text):
    """How wide it is, rather more than less, without its values, which are as wide in every language."""
    out = 0
    for it in unicodedata.normalize("NFC", VALUE.sub("", text)):
        out += SQUARE if unicodedata.east_asian_width(it) in "WF" else WIDTH.get(unicodedata.normalize("NFD", it)[0], USUAL)
    return out


def made_up(text, said=()):
    """With letters that show it, longer than the English by a third, and in each line at least as wide as any of `said`, the same in the languages that
    there are. What fills it up is in pieces no longer than their longest word, so that it goes on in the next line where they do."""
    letters = str.maketrans("aceinosuyACEINOSUY", "áçéîñöšüýÁÇÉÎÑÖŠÜÝ")
    lines, theirs = text.split("\n"), [it.split("\n") for it in said]
    longest = max([10] + [len(word) for it in (text, *said) for word in VALUE.sub("", it).split() if not any(unicodedata.east_asian_width(c) in "WF" for c in word)])
    out = []
    for n, line in enumerate(lines):
        own = "".join(it if at % 2 else it.translate(letters) for at, it in enumerate(re.split(r"(\{\w+\})", line)))
        short = max([width(it[n]) for it in theirs if n < len(it)] + [0]) - PLAIN * width(("[" if n == 0 else "") + line + ("]" if n + 1 == len(lines) else ""))
        more = max(round(len(VALUE.sub("", line)) * 0.35), math.ceil(short / FILL))
        if more <= 0: fill = ""
        elif len(line.split(" ")[-1]) + more <= longest: fill = "~" * more
        else: fill = "".join(" " + "~" * min(longest, more - at) for at in range(0, more, longest))
        out.append(own + fill)
    return "[" + "\n".join(out) + "]"


def made(books, text):
    """The text in the made-up language, form by form. All of them are as wide as the widest form of any language."""
    said = [it for book in books for it in (*book.of(text).values(), book.of_windows(text)) if it]
    # English may have the number in words where another language has a digit or two.
    counted = lambda own: [VALUE.sub(lambda it: it.group(0) if it.group(0) in own else "00", there) for there in said]
    return FORMS.join(made_up(it, counted(it)) for it in text.forms)


def packed(all, with_made, windows=False):
    """What src/words.rt reads. The phone's page has its own part, ready to be sent: said.js with the language in it."""
    of_phone = lambda it: any("/web/" in place for place in it.places)
    order = [it for it in all.values() if any("/web/" not in place for place in it.places)]
    page = [it for it in all.values() if of_phone(it)]
    head = b"battle words 2\n\0" + bytes(4) + struct.pack("<I", len(order)) + b"".join(struct.pack("<I", it.key) for it in order)
    several, there = [], books()
    for book in there:
        def said(text, windows=False, book=book):
            had = book.of(text)
            if had and windows and book.of_windows(text): return book.of_windows(text)
            # One form is for any number. Where the one for millions isn't there, the last is.
            return had.get("other", "") if set(had) <= {"other"} else FORMS.join(had.get(it) or had.get("other", "") for it in LANGUAGES[book.code])
        several.append((book.code, LANGUAGES[book.code], said))
    if with_made: several.append((MADE_UP, TWO, lambda text, windows=False: made(there, text)))
    head += struct.pack("<I", len(several))
    at, table, body, seen = len(head) + 36 * len(several), b"", b"", {}
    for code, forms, said in several:
        # The page is read on a phone, whatever runs battle.
        data = "".join(said(it, windows) + "\0" for it in order).encode()
        # Each has to have its own texts, and not those of the one that was read last.
        if data.strip(b"\0") and seen.setdefault(data, code) != code: raise Wrong(f"{code} would say what {seen[data]} says")
        small, script = zlib.compress(data, 9), scripted(code, forms, [(it.key, said(it)) for it in page])
        table += code.encode().ljust(16, b"\0") + struct.pack("<IIIII", at + len(body), len(small), len(data), at + len(body) + len(small), len(script))
        body += small + script
    # The sum of all that is behind it, so that a broken file is no language.
    all = (head + table + body)[20:]
    return head[:16] + struct.pack("<I", zlib.adler32(all)) + all


def scripted(code, forms, said):
    """said.js for a language, as gzip."""
    source = read("src/phone/web/said.js")
    base36 = lambda n: (base36(n // 36) if n > 35 else "") + "0123456789abcdefghijklmnopqrstuvwxyz"[n % 36]
    own = 'battleLanguage = "en", SAID = {}, FORMS = ["one", "other"]'
    if own not in source: raise Wrong(f"src/phone/web/said.js has no {own}")
    texts = json.dumps({base36(key): text for key, text in sorted(said) if text}, ensure_ascii=False, separators=(",", ":"))
    source = source.replace(own, f'battleLanguage = {json.dumps(code)}, SAID = {texts}, FORMS = {json.dumps(forms)}')
    return pack.packed(pack.smaller("said.js", source).encode())


# ---- What to do

def main(words):
    what, rest = (words[0] if words else "help"), words[1:]
    if what in ("help", "-h", "--help"): print(__doc__); return 0
    all, wrong = texts()
    if what == "pack":
        # What is wrong is for `check` to say: a build goes on, and says that in English.
        put(rest[0], packed(all, "--made-up" in rest, "--windows" in rest))
        return 0
    if what == "sync":
        if wrong: print("\n".join(wrong), file=sys.stderr); return 1
        about = notes()
        for book in books():
            if rest and book.code not in rest: continue
            is_new = put(book.path, written(book, all, about))
            left = sum(not book.of(it) for it in all.values())
            print(f"words/{book.code}.txt: {'changed' if is_new else 'as it was'}, {left} of {len(all)} to translate")
        return 0
    if what == "check":
        about = notes()
        wrong += korean_alone()
        wrong += [f"words/notes.txt: “{id[0][-1]}” isn't in the code" for id in about if id not in all]
        for book in books():
            if book.double: wrong.append(f"words/{book.code}.txt has a text twice")
            if written(book, all, about) != book.text: wrong.append(f"words/{book.code}.txt isn't in step with the code: tools/words.py sync")
            wrong += faults(book, all, about)
            left = [it for it in all.values() if not book.of(it)]
            if left and (book.code in ALWAYS or "--all" in rest): wrong.append(f"words/{book.code}.txt lacks {len(left)}, such as “{left[0].english}”")
        if wrong: print("\n".join(wrong), file=sys.stderr); return 1
        print(f"{len(all)} texts, and " + ", ".join(it.code for it in books()) + " are in step")
        return 0
    if what == "left":
        for book in books(): print(f"{book.code:8} {sum(not book.of(it) for it in all.values()):5} of {len(all)}")
        return 0
    if what == "todo":
        book = Book(rest[0])
        for id, it in book.said.items():
            if id in all and not forms_of(it, book.code): print("\n".join(f"{name}: {escaped(value)}".rstrip() for name, value in it.items()) + "\n")
        return 0
    if what == "find":
        several = books()
        for text in all.values():
            lines = ["en: " + escaped(" / ".join(text.forms))] + [f"{it.code}: " + escaped(" / ".join(it.of(text).values())) for it in several]
            if builtin_all(word.lower() in "\n".join(lines).lower() for word in rest): print("  ".join(text.places) + "\n  " + "\n  ".join(lines))
        return 0
    if what == "new":
        code, name = rest
        if code not in LANGUAGES: print(f"words.py: add {code} here and to LANGUAGES and `form` of src/words.rt first", file=sys.stderr); return 1
        put(os.path.join(WORDS, code + ".txt"), HEAD.format(code=code, name=name))
        return main(["sync", code])
    if what == "strings":
        # `strings FOLDER`: a folder for each language, as a bundle has them. Without one for English, macOS takes another for the only one.
        for code in ["en"] + [it.code for it in books()]:
            os.makedirs(os.path.join(rest[0], code + ".lproj"), exist_ok=True)
            book, lines = Book(code) if code != "en" else None, []
            for name, text in asked(read(PLIST)):
                said = (book.of(all[(text,), ""]).get("other") if book else None) or text
                quoted = said.replace("\\", "\\\\").replace('"', '\\"')
                lines.append(f'"{name}" = "{quoted}";\n')
            put(os.path.join(rest[0], code + ".lproj", "InfoPlist.strings"), "".join(lines))
        return 0
    print(f"words.py: what is {what}?", file=sys.stderr)
    return 64


builtin_all = all
if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except Wrong as e: sys.exit(f"words.py: {e}")
