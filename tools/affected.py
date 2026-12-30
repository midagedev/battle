#!/usr/bin/env python3
"""affected.py [BASE]: which tests a change touches, from the text of the sources alone.

  tools/affected.py            what to run for all that differs from main, for a person: the unit tests, the near drives, and why
  tools/affected.py --unit     the names of the unit tests, one per line, or `all`
  tools/affected.py --drives   the near drives as `tools/drive.sh` takes them, one per line, after `all` if it should be all.
                               With --every all drives that check something here, and on stderr which don't and why
  tools/affected.py --all      the drives that may be concerned as well, with why
  tools/affected.py --at REV BASE   as if REV were checked out, to look at the past

A change is what differs between two versions of an item (a function, a type, a constant...) without its comments and spaces.
Who uses an item is read from the names in the others. A unit test is picked if it reaches a changed item over any number of
steps, or is in a changed module. A drive reaches everything, since it opens the app, so drives are weighed instead: `near`.
What this can't see is in docs/WHY.md 130. Where it can't tell, it takes more, and says so.
"""
import io
import math
import os
import re
import subprocess
import sys
import tarfile
import time
from bisect import bisect_right
from collections import defaultdict, deque

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---- Reading: comments and texts go, and a file falls into items by its indentation

LEX = re.compile(r'''//[^\n]*|/\*.*?\*/|\bb?r(\#*)".*?"\1|b?"(?:[^"\\]|\\.)*"|b?'(?:\\(?:u\{[0-9a-fA-F]+\}|x..|.)|[^\\'\n])\'''', re.S)
LINE = re.compile(r"[^\n]")
HEAD = r'''^(?:%(in)s\#\[[^\n]*\n(?:\ *\n)*)*%(in)s(?:\#\[[^\]\n]*\]\ ?)*(?:pub(?:\([^)\n]*\))?\ )?
    (?:(?:default|const|unsafe|async|extern(?:\ "\ *")?)\ )*(?:(fn|struct|enum|union|trait|impl|type|const|static|mod|use|macro_rules!|extern)\b!?|(\w+)!)\s*(\w+)?'''
HEADS = [re.compile(HEAD.replace("macro_rules!", "macro_rules") % {"in": "\\ " * n}, re.M | re.X) for n in (0, 4, 8, 12)]
ROW = re.compile(r"^ {4}(?:\w+ )*([A-Z][A-Z0-9_]+)\b[^\n]*=", re.M)
NAME = re.compile(r"(?<!(?<!\.)\.)(?<!\w)[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*")
CALL = re.compile(r"(?<!\.)\.([A-Za-z_]\w*)(?=\(|::<)")
CALLED = re.compile(r"(?<![.\w:])([a-z_]\w*)\s*(?:::<[^()]*>)?\(")
# What names a value of its own in a function: `let`, `for`, a parameter, a closure's, the left of an arm.
BINDS = re.compile(r"\blet\b([^=;]*)=|\bfor\b([^{;]*?)\bin\b|([a-z_]\w*)\s*:(?!:)|(?<=[(,= ])\|([^|\n;{}]*)\|")
LOW = re.compile(r"\b[a-z_]\w*")
IN_TEXT = re.compile(r"\{([A-Z][A-Z0-9_]+)\b")
USE = re.compile(r"\buse ([^;]+);")
HANDLER = re.compile(r'sel\((" *")\)\s*,\s*([a-z_]\w*(?:::\w+)*)\s*[,)]')
# Names that the standard library's types have too. A call of one says nothing without a type of ours beside it.
STD = set("""add all any append args as_bytes as_mut as_ref as_slice as_str borrow bytes chars clear clone cmp collect contains count
dedup default deref drain drop end ends_with entry env eq err expect extend filter find first flush fmt from get get_mut hash id insert into
into_iter is_empty is_file is_none is_ok is_some iter iter_mut join keys kill last len lines load lock map max min name new next
ok open parent parse path pop position pos print push push_str read remove replace retain rev send set show size skip sort spawn split start
starts_with stop store sum swap take then time to_owned to_string trim truncate unwrap wait write zip""".split())


class Item:
    __slots__ = ("id", "name", "kind", "module", "owner", "trait", "code", "texts", "names", "calls", "test", "uses")

    def __init__(self, id, name, kind, module, owner="", trait="", test=False):
        self.id, self.name, self.kind, self.module, self.owner, self.trait, self.test = id, name, kind, module, owner, trait, test
        self.code, self.texts, self.uses = "", [], []
        self.names, self.calls = (), ()


def blank(source):
    """The source without comments and texts, as long as before, and the texts with where they are."""
    texts = []

    def gone(found):
        it = found.group()
        if it[0] == "/":
            return " " * len(it) if "\n" not in it else LINE.sub(" ", it)
        if it[0] == "'" or it[:2] == "b'":
            texts.append((found.start(), it))
            return "0" * len(it)
        texts.append((found.start(), it))
        inside = " " * (len(it) - 2) if "\n" not in it else LINE.sub(" ", it[1:-1])
        return '"' + inside + '"'
    return LEX.sub(gone, source), texts


def implements(head):
    """(type, trait) of `impl<T> Trait for Type<T> where ...`."""
    head = head.replace("->", "  ")
    while True:
        less = re.sub(r"<[^<>]*>", "", head)
        if less == head:
            break
        head = less
    head = re.sub(r"^.*?\bimpl\b", "", head, flags=re.S).split(" where ")[0]
    trait, _, owner = head.rpartition(" for ")
    last = lambda it: (re.findall(r"\w+", it) or ["?"])[-1]
    return last(owner), last(trait) if trait else ""


class Reader:
    """One file into items."""

    def __init__(self, path, module, source, notes):
        self.module, self.items, self.mods, self.tables = module, [], {module}, []
        self.code, self.texts = blank(source)
        self.at = [it[0] for it in self.texts]
        self.is_tests = module.endswith("::tests")
        if self.code.count("{") != self.code.count("}"):
            notes.append(f"{path} isn't read well: its braces don't match, so all of it counts as changed together")
            self.item(module + "::?", "?", "file", module, 0, len(self.code))
            return
        self.part(0, len(self.code), 0, module, "", "", self.is_tests)

    def item(self, id, name, kind, module, begin, end, owner="", trait="", test=False):
        it = Item(id, name, kind, module, owner, trait, test)
        it.code = self.code[begin:end]
        a, b = bisect_right(self.at, begin - 1), bisect_right(self.at, end - 1)
        it.texts = [text for _, text in self.texts[a:b]]
        self.items.append(it)
        return it

    def part(self, begin, end, level, module, owner, trait, tests):
        code = self.code
        heads = list(HEADS[level].finditer(code, begin, end)) if level < len(HEADS) else []
        first = heads[0].start() if heads else end
        if code[begin:first].strip() and not owner:
            self.item(module + "::!", "!", "head", module, begin, first)
        for n, head in enumerate(heads):
            at, to = head.start(), heads[n + 1].start() if n + 1 < len(heads) else end
            kind, macro, name = head.groups()
            prefix = f"{module}::{owner}" if owner else module
            if trait:
                prefix += f"::<{trait}>"
            if macro:
                self.rows(macro, at, to, module)
            elif kind == "impl":
                brace = code.find("{", at, to)
                kin, of = implements(code[at:brace])
                line = code.find("\n", brace, to)
                whole = f"{module}::{kin}" + (f"::<{of}>" if of else "")
                inner = HEADS[level + 1].search(code, line, to) if line >= 0 and level + 1 < len(HEADS) else None
                if not inner:
                    # All of it in a line or two, or without anything that has a name.
                    it = self.item(whole + "::*", "*", "impl", module, at, to, kin, of)
                    it.name = " ".join(re.findall(r"\bfn (\w+)", it.code))
                else:
                    self.item(whole + "::!", "!", "impl", module, at, inner.start(), kin, of)
                    self.part(inner.start(), to, level + 1, module, kin, of, tests)
            elif kind == "trait":
                self.item(f"{module}::{name}", name, kind, module, at, to)
            elif kind == "mod" and "{" in code[at:to]:
                inside = f"{module}::{name}" if module else name
                self.mods.add(inside)
                self.part(code.index("{", at) + 1, to, level + 1, inside, "", "", tests or name == "tests")
            elif kind == "extern" or (kind and "extern" in head.group() and name is None):
                # Each function of a block is one that is linked.
                for it in re.finditer(r"\bfn (\w+)", code[at:to]):
                    self.item(f"{module}::{it.group(1)}", it.group(1), "extern", module, at, at)
                self.item(module + "::extern", "extern", "extern", module, at, to)
            elif kind == "use":
                self.item(f"{module}::use", "use", "use", module, at, to)
            elif kind == "mod":
                self.item(f"{module}::mod", "mod", "mod", module, at, to)
            else:
                is_test = kind == "fn" and "#[test]" in head.group()
                it = self.item(f"{prefix}::{name}", name, kind, module, at, to, owner, trait, is_test)
                if kind == "macro_rules" and "#[macro_export]" in head.group():
                    it.kind = "exported"

    def rows(self, macro, begin, end, module):
        """`table! { Words FONT = ...; }`: a constant for each row, as the macro makes them."""
        rows = list(ROW.finditer(self.code, begin, end))
        self.item(f"{module}::{macro}!", macro, "call", module, begin, rows[0].start() if rows else end)
        if rows:
            self.tables.append((macro, module, [row.group(1) for row in rows]))
        for n, row in enumerate(rows):
            self.item(f"{module}::{row.group(1)}", row.group(1), "const", module, row.start(), rows[n + 1].start() if n + 1 < len(rows) else end)


def modules_of(files):
    """src/worktree/left.rt -> worktree::left, examples/keys.rt -> @keys, and @phone_page::phone_term for one that is part of another."""
    common = {path[9:-3] for path in shared(files)}
    whole = {name: path[9:-3] for path, source in files.items() if path.startswith("examples/") for name in re.findall(r"^mod (\w+);", source, re.M) if name not in common}
    modules = {}
    for path in files:
        root, _, rest = path.partition("/")
        rest = rest[:-3].replace("/", "::")
        if root == "examples":
            modules[path] = f"@{whole[rest]}::{rest}" if rest in whole else "@" + rest
        else:
            modules[path] = {"lib": "", "main": "@@main"}.get(rest, rest)
    return modules


def fingerprint(item):
    return "".join(item.code.split()) + "\0".join(item.texts)


SAYS = re.compile(r"\b(?:tr|say|word)!")


def is_said_alone(old, new):
    """Whether an item only says something else than before: all but its texts is the same, and what differs of those is for a person."""
    if len(old) != 1 or len(new) != 1 or not SAYS.search(new[0].code) or len(old[0].texts) != len(new[0].texts):
        return False
    # Texts of another length leave as many spaces in the code as they have letters.
    return "".join(old[0].code.split()) == "".join(new[0].code.split()) and all(a == b or plain(a) and plain(b) for a, b in zip(old[0].texts, new[0].texts))


# ---- Who uses what

def spread(text, before=""):
    """`a::{b, c as d}` -> (a::b, b), (a::c, d)."""
    text = text.strip()
    brace = text.find("{")
    if brace < 0:
        path, _, other = text.partition(" as ")
        path = before + path.strip()
        if path.endswith("::self"):
            path = path[:-6]
        yield path, (other.strip() or path.rsplit("::", 1)[-1])
        return
    head, inside, depth, last = before + text[:brace].strip(), text[brace + 1:text.rindex("}")], 0, 0
    for n, c in enumerate(inside + ","):
        depth += (c == "{") - (c == "}")
        if c == "," and depth == 0:
            if inside[last:n].strip():
                yield from spread(inside[last:n], head)
            last = n + 1


# The keys by their places, as drives press them: `on.key("ㅈ", 13, CMD)`.
CODES = dict(zip((0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 31, 32, 34, 35, 37, 38, 40, 41, 43, 45, 46, 47, 44, 50, 125, 126),
                 "a s d f h g z x c v b q w e r y t o u i p l j k ; , n m . / ` down up".split()))
STATE = re.compile(r"\b(?:Mutex|Atomic\w+|RefCell|Cell|Once\w*|RwLock)\b")
PRESS = re.compile(r"\b(\d+),\s*((?:drive::)?(?:CMD|CTRL|ALT|SHIFT)\b(?:\s*\|\s*(?:drive::)?(?:CMD|CTRL|ALT|SHIFT)\b)*)")


def binds(code):
    parts = [part for found in BINDS.findall(code) for part in found if part]
    if "=>" in code:
        parts += [re.split(r"[\n{};]", it)[-1] for it in code.split("=>")[:-1]]
    return {low for part in parts for low in LOW.findall(part)}


class Graph:
    def __init__(self, files, notes):
        """`files`: path -> source."""
        self.items, self.mods, self.notes = [], {""}, notes
        self.modules, tables = modules_of(files), []
        self.common = {self.modules[path]: {self.modules[it] for it in users} for path, users in shared(files).items() if path in self.modules}
        for path in sorted(files):
            it = Reader(path, self.modules[path], files[path], notes)
            self.items += it.items
            self.mods |= it.mods
            tables += it.tables
        # What a macro makes of all rows together, such as a list of them, uses each.
        bodies = {it.name: it.code for it in self.items if it.kind in ("macro_rules", "exported")}
        for macro, module, rows in tables:
            for name in set(re.findall(r"\b(?:static|const) ([A-Z]\w*)", bodies.get(macro, ""))):
                it = Item(f"{module}::{name}", name, "const", module)
                it.code = " ".join(rows)
                self.items.append(it)
        self.by_id, self.scope, self.globs = defaultdict(list), defaultdict(dict), defaultdict(list)
        self.methods, self.of_type, self.memo = defaultdict(list), defaultdict(list), {}
        for n, it in enumerate(self.items):
            self.by_id[it.id].append(n)
            if it.owner:
                self.of_type[f"{it.module}::{it.owner}"].append(n)
                for name in it.name.split():
                    if name not in "!*":
                        self.methods[name].append(n)
            elif it.kind not in ("use", "mod", "head"):
                self.scope[it.module].setdefault(it.name, []).append(n)
                if it.kind == "exported":
                    self.scope[""].setdefault(it.name, []).append(n)
        self.imports = defaultdict(dict)
        for it in self.items:
            if "use " in it.code:
                for found in USE.findall(it.code):
                    for path, name in spread(" ".join(found.split())):
                        if name == "*":
                            self.globs[it.module].append(path[:-3])
                        else:
                            self.imports[it.module].setdefault(name, path)
        self.connect()

    def root(self, module):
        return module.split("::")[0] if module.startswith("@") and not module.startswith("@@") else ""

    def lookup(self, module, name, seen=(), before=False):
        """What a name is in a module: ("mod", path), a list of items, or None. `before`: it stands before `::`, so of a function and a
        module with one name it is the module."""
        key = (module, name, before)
        if key in self.memo:
            return self.memo[key]
        if key in seen:
            return None
        seen = seen + (key,)
        found = self.scope[module].get(name)
        if found and before and self.items[found[0]].kind in ("fn", "extern"):
            found = None
        if not found:
            inside = f"{module}::{name}" if module else name
            if inside in self.mods:
                found = ("mod", inside)
        if not found and name in self.imports[module]:
            found = self.resolve(module, self.imports[module][name].split("::"), seen, name)
        if not found:
            for path in self.globs[module]:
                at = self.resolve(module, path.split("::"), seen)
                if isinstance(at, tuple):
                    found = self.lookup(at[1], name, seen, before)
                    if found:
                        break
        if len(seen) == 1 or found:
            self.memo[key] = found
        return found

    def resolve(self, module, path, seen=(), of=None):
        first, rest = path[0], path[1:]
        if first == "crate":
            at = ("mod", self.root(module))
        elif first == "battle":
            at = ("mod", "")
        elif first == "self":
            at = ("mod", module)
        elif first == "super":
            at = ("mod", module.rpartition("::")[0])
        elif first == of:
            # `use find;` or `use other as other`: another crate, or a module beside it.
            at = ("mod", first) if first in self.mods and not rest else None
        else:
            at = self.lookup(module, first, seen, bool(rest))
        for n, name in enumerate(rest):
            if at is None:
                return None
            if isinstance(at, tuple):
                if name == "super":
                    at = ("mod", at[1].rpartition("::")[0])
                else:
                    at = self.lookup(at[1], name, seen, n + 1 < len(rest))
            else:
                # `Type::method`, or a variant, which is the type.
                it = self.items[at[0]]
                inside = [m for m in self.of_type.get(f"{it.module}::{it.name}", ()) if name in self.items[m].name.split()]
                return inside or at
        return at

    def connect(self):
        items = self.items
        count = len(items)
        self.uses = [set() for _ in range(count)]
        # What isn't a use, but a way for a drive, which runs all of the app: a key and its method, and what is left in a `static`.
        self.says = [set() for _ in range(count)]
        # Whether others than its own module can see it.
        seen = [bool(re.search(r"^\s*(?:#\[[^\n]*\s*)*pub\b", it.code)) for it in items]
        for n, it in enumerate(items):
            if it.owner and seen[n]:
                kin = self.scope[it.module].get(it.owner)
                seen[n] = not kin or seen[kin[0]]
        weak = []
        # Methods that AppKit calls by a text: whoever says that text may mean them.
        handlers, registers = defaultdict(set), set()
        for n, it in enumerate(items):
            if "sel(" not in it.code or "add_one" not in it.code and "add(" not in it.code and "class_addMethod" not in it.code:
                continue
            at = 0
            for found in HANDLER.finditer(it.code):
                quote = it.code.count('"', 0, found.start(1)) // 2
                texts = [text for text in it.texts if text[0] != "'" and text[:2] != "b'"]
                target = self.resolve(it.module, found.group(2).split("::"))
                if isinstance(target, list) and quote < len(texts):
                    handlers[texts[quote]] |= set(target)
                    registers.add(n)
        for n, it in enumerate(items):
            uses = self.uses[n]
            if it.kind in ("use", "mod"):
                continue
            names = set(NAME.findall(it.code))
            called = bound = None
            for text in it.texts:
                if "{" in text:
                    names.update(IN_TEXT.findall(text))
                if n not in registers and text in handlers and len(handlers[text]) <= 2:
                    self.says[n] |= handlers[text]
            module, scope, imports, mods = it.module, self.scope[it.module], self.imports[it.module], self.mods
            for name in names:
                path = name.split("::")
                if path[0] == "Self" and it.owner:
                    path[0] = it.owner
                    if len(path) == 1:
                        continue
                target = self.lookup(module, path[0]) if len(path) == 1 else self.resolve(module, path)
                if isinstance(target, list):
                    if len(path) == 1 and name[0].islower() and items[target[0]].kind in ("fn", "extern"):
                        # Many values have the name of a function: `let first = ...`.
                        if called is None:
                            called = set(CALLED.findall(it.code))
                        if name not in called:
                            if bound is None:
                                bound = binds(it.code)
                            if name in bound:
                                continue
                    uses.update(target)
            if it.owner:
                # A method is of its type. What a type does for a trait is done without its name.
                kin = self.lookup(module, it.owner)
                if isinstance(kin, list):
                    uses.update(kin)
                    if it.trait or it.name == "!":
                        for m in kin:
                            self.uses[m].add(n)
            uses.discard(n)
            calls = set(CALL.findall(it.code))
            it.calls = calls
        self.pressed(handlers)
        self.kinds = [self.types_in(n) for n in range(count)]
        again = range(count)
        # Twice, as a method that was found tells of more types: `store.change(|book| book.add(...))`.
        for last in (False, True):
            open_ones = []
            for n in again:
                it, near, is_open = items[n], None, False
                for name in it.calls:
                    # Those that it can see: not a drive's, and what isn't `pub` only from its own module.
                    able = [m for m in self.methods.get(name, ()) if (seen[m] or items[m].trait) and items[m].module[:1] != "@"
                            or items[m].module == it.module or it.module.startswith(items[m].module + "::")]
                    if not able:
                        continue
                    if name not in STD and len(able) == 1:
                        weak.append((n, able))
                        continue
                    if near is None:
                        near = set(self.kinds[n])
                        for m in tuple(self.uses[n]):
                            near |= self.kinds[m]
                    fit = [m for m in able if f"{items[m].module}::{items[m].owner}" in near]
                    if fit:
                        weak.append((n, fit))
                    elif not last:
                        is_open = True
                    elif name not in STD:
                        weak.append((n, able))
                if is_open:
                    open_ones.append(n)
            for n, them in weak:
                self.uses[n].update(them)
                self.uses[n].discard(n)
            again = open_ones
        self.share()

    def pressed(self, handlers):
        """What a drive presses is a method too: the key is in the settings, by whose name a table has the method."""
        name_of, method_of = {}, {}
        for n, it in enumerate(self.items):
            if it.module.startswith("@") or not any(text.startswith('"key.') for text in it.texts):
                continue
            for one, two in zip(it.texts, it.texts[1:]):
                if one.startswith('"key.') and two.endswith('\\0"'):
                    method_of[one] = two
                elif one.startswith('"key.') and "+" in two:
                    keys = frozenset(two.strip('"').split("+"))
                    for keys in [keys - {"arrow"} | {arrow} for arrow in ("up", "down")] if "arrow" in keys else [keys]:
                        name_of[keys] = one, n
        for n, it in enumerate(self.items):
            if it.module.startswith("@") and name_of:
                for code, held in PRESS.findall(it.code):
                    keys = frozenset(held.lower().replace("drive::", "").replace("|", " ").split()) | {CODES.get(int(code), code)}
                    name, setting = name_of.get(keys, (None, None))
                    if name:
                        self.says[n] |= handlers.get(method_of.get(name), set()) | {setting}

    def share(self):
        """What a function leaves in a `static` reaches the others that look there."""
        for n, uses in enumerate(self.uses):
            for m in uses:
                it = self.items[m]
                if it.kind == "static" and STATE.search(it.code) and not self.items[n].test:
                    self.says[m].add(n)

    def types_in(self, n):
        it = self.items[n]
        kinds = {f"{self.items[m].module}::{self.items[m].name}" for m in self.uses[n] if self.items[m].kind in ("struct", "enum", "type", "trait")}
        if it.owner:
            kinds.add(f"{it.module}::{it.owner}")
        elif it.kind in ("struct", "enum", "type", "trait"):
            kinds.add(it.id)
        return kinds

    def users(self):
        back = [[] for _ in self.items]
        for n, uses in enumerate(self.uses):
            for m in uses:
                back[m].append(n)
        return back


def shown(id):
    """An item as one would write it."""
    return re.sub(r"::(!|\*)$", "", id).replace("@@main", "main").lstrip("@").lstrip(":") or "lib.rt"


# ---- What changed

def compare(old, new):
    """Ids of items that differ between two versions of a file, those that are gone, and whether only tests did."""
    def table(items):
        all = defaultdict(list)
        for it in items:
            all[it.id].append(fingerprint(it))
        return all
    was, now = table(old), table(new)
    changed = {id for id in now if sorted(now[id]) != sorted(was.get(id, []))}
    return changed, {id for id in was if id not in now}


# ---- Drives

# What a run of all leaves out, and why: whole drives, and parts of one. A part is done only when its word is given to the drive, and which there are is
# read from the drive itself (`parts_of`), so a new one is run with all until it is named here.
FILM, SPEED, EYES, CLAUDE, STEP, AGAIN = ("makes a film", "measures how fast something is, for tools/measure.sh or by hand", "draws for a person, and checks nothing",
    "needs the real Claude Code", "is a step that the drive begins itself", "is in another one too")
LINUX = "needs a Linux machine for tests, and says so without one: docs/LINUX.md"
NO_CHECK = {"scene": FILM, "film": FILM, "film4": FILM, "film41": FILM, "film41_back": FILM, "film41_turn": FILM, "film_chat": FILM, "site_clip": FILM,
            "calm": SPEED, "flood": SPEED, "measure": SPEED, "trees_time": SPEED, "settings_time": SPEED, "find_speed": SPEED,
            "load_live": EYES, "bundle": EYES, "window": EYES, "cover": EYES, "drive": EYES, "felt": "plays something for a hand on the trackpad",
            "links_real": CLAUDE, "hosts_real": "needs a real other machine", "hosts_slow": "needs a real other machine",
            "host_add": LINUX, "host_linux": LINUX, "host_put": LINUX,
            **{f"phone_page {it}": EYES for it in ("look", "new look", "lead look", "close look", "chat look", "file look", "voice look", "photo look", "resume look", "home look",
                                                   "tall look", "thumbs look", "term look", "drawn look", "keys look", "readme")},
            "phone_page film": FILM, "phone_page doors film": FILM, "phone_page doors look": EYES, "phone_page reel": FILM, "phone_page cost": SPEED, "phone_page voice real": "needs a person who lets it hear speech",
            "phone_page stay": "waits for a person's browser until it is ended",
            "chat many": EYES, "chat speed": SPEED, "settings_view tabs": EYES, "settings_view worn": EYES, "settings_view many": EYES,
            "first again": STEP, "first placed": STEP, "first pictures": EYES, "home pictures": EYES, "menu pictures": EYES, "hints list": EYES,
            "sidebar pictures": EYES, "sidebar moves": SPEED, "opening film": FILM, "opening look": EYES, "opening time": SPEED, "flow idle": SPEED, "flow cost": SPEED, "load speed": SPEED,
            "look_back film": FILM, "look_back sheet": FILM, "look_back findfilm": FILM, "look_back time": SPEED, "look_back cost": SPEED, "look_back findtime": SPEED,
            "look_back hands": AGAIN, "look_back lanes": AGAIN, "look_back words": EYES, "look_back at": EYES, "look_back folds": EYES, "look_back touched": EYES,
            **{f"change_account {it}": STEP for it in ("quit-early", "quit-late", "after", "between", "elsewhere")}, "lead elsewhere": STEP, "phone_page folders projects look": EYES, "phone_tab crash": STEP, "room look": EYES,
            "order app": STEP, "order again": STEP, "shell finder": STEP, "shell write": STEP, "shell bundled": STEP, "font_start one": STEP,
            "font_start early": "shows what AppKit doesn't bear", "account real": CLAUDE, "agent watch": "prints what a person's daemon says",
            "back mine": "reads the records of a person", "pace mine": "reads the records of a person"}
WINDOWS = "examples/win/ runs on Windows: tools/win/window-check.sh, break-check.sh and tarae-check.sh"


def shared(files):
    """Files in examples/ that more than one drive has a `mod` of -> those drives."""
    out = defaultdict(list)
    for path, source in files.items():
        if path.startswith("examples/"):
            for name in re.findall(r"^mod (\w+);", source, re.M):
                out[f"examples/{name}.rt"].append(path)
    return {path: users for path, users in out.items() if len(users) > 1}


# How a drive looks at the words it was given: `if words.first().is_some_and(|it| it == "new") {`, the arms of `match given.first()... {`, and
# `_ if has("file") && has("big") =>`. What follows is what it does then. `::main(` there is another program that the drive stands for.
IF = re.compile(r"""^ *(?:\} else |let \w+ = )?if (?:(?:words|given)\.(?:first|get|iter)\(\w*\)\.(?:is_some_and|any)\(\|\w+\| \*?\w+ == "([\w-]+)"\)|word\(1\) == "([\w-]+)"|(?:words|given)\[0\] == "([\w-]+)"|let \[[^\]\n]*\] = (?:words|given) && \w+ == "([\w-]+)")(.*)""", re.M)
MATCH = re.compile(r"^( *)(?:let \w+ = )?match (?:(?:words|given)\.(?:first|get)\(|what\b)[^\n]*\{\n(.*?)^\1\}", re.M | re.S)
ARM = re.compile(r"""^ *((?:Some\()?"[\w-]+"\)?(?: \| (?:Some\()?"[\w-]+"\)?)*) =>(.*)""", re.M)
HAS = re.compile(r"""^ *_ if ((?:has\("[\w-]+"\)|is_look)(?: && (?:has\("[\w-]+"\)|is_look))*) =>(.*)""", re.M)


def parts_of(source):
    """The words by which a drive is asked for a part of it alone -> what it does then."""
    source = re.sub(r"^ *//.*", "", source, flags=re.M)
    found = []
    for _, body in MATCH.findall(source):
        found += [(word, then) for words, then in ARM.findall(body) for word in re.findall(r'"([\w-]+)"', words)]
    found += [(" ".join(re.findall(r"[\w-]+", re.sub(r'has\("|"\)', "", words.replace("is_look", "look")))), then) for words, then in HAS.findall(source)]
    # Last, as such a line may only make something ready for a part that is done further down.
    found += [(next(filter(None, words)), then) for *words, then in IF.findall(source)]
    out = {}
    for words, then in found:
        # What a drive calls itself with, once it has made a home folder. By itself that checks nothing.
        if words in ("inside", "bare"):
            continue
        if not re.search(r"\bmain\(", then):
            out.setdefault(words, then)
    return out


def drives_of(graph, files):
    """As `tools/drive.sh` takes them -> the items that each is made of: `phone_page term` is what is called for that word, and what that calls."""
    drives, common, items = {}, shared(files), graph.items
    for path, module in graph.modules.items():
        # Those for Windows, and what several of them share.
        if path.startswith("examples/win/") or path in common or not re.match(r"@[^@:]+$", module) or not re.search(r"^(?:pub )?fn main\(", files[path], re.M):
            continue
        name, begins = module[1:], {}
        for words, then in ({} if name in NO_CHECK else parts_of(files[path])).items():
            begins[f"{name} {words}"] = next((at for call in re.findall(r"([a-z_]\w*(?:::[a-z_]\w*)*)\(", then)
                                              for at in [graph.resolve(module, call.split("::"))] if isinstance(at, list) and items[at[0]].module.startswith("@")), [])
        inside = {n for n, it in enumerate(items) if it.module == module or it.module.startswith(module + "::")}
        def reach(those, without=()):
            seen, queue = set(those), deque(those)
            while queue:
                for m in graph.uses[queue.popleft()]:
                    if m in inside and m not in seen and m not in without:
                        seen.add(m)
                        queue.append(m)
            return seen
        parts = {it: reach(at) for it, at in begins.items() if at}
        # What the drive does without a word is all but that. What a part does that isn't run by itself is seen there.
        apart = {n for it, at in begins.items() if it not in NO_CHECK for n in at}
        whole = inside - set().union(*(those for it, those in parts.items() if it not in NO_CHECK))
        drives[name] = whole | reach(graph.by_id.get(f"{module}::main", ()), apart)
        drives.update({it: parts.get(it, drives[name]) for it in begins})
    return drives


STEPS, DAMP = 6, 0.7


def attention(graph, drives):
    """Drive -> item -> how much of what it does goes there, if each thing used all that it names equally. So what everything uses, and
    what uses everything, such as `app::open`, says little."""
    out = {}
    for name, those in drives.items():
        mass, total = defaultdict(float), defaultdict(float)
        for n in those:
            for m in graph.uses[n] | graph.says[n]:
                if not graph.items[m].module.startswith("@"):
                    mass[m] += 1.0
        whole = sum(mass.values()) or 1.0
        mass = {m: it / whole for m, it in mass.items()}
        for _ in range(STEPS):
            following = defaultdict(float)
            for n, it in mass.items():
                total[n] += it
                uses = graph.uses[n] | graph.says[n]
                if it > 1e-5 and uses:
                    each = it * DAMP / len(uses)
                    for m in uses:
                        following[m] += each
            mass = following
        out[name] = total
    return out


def way(graph, those, wanted):
    """The shortest way from a drive to one of the wanted: the items on it."""
    before = dict.fromkeys(sorted(those))
    queue = deque(before)
    while queue:
        n = queue.popleft()
        if n in wanted and not graph.items[n].module.startswith("@"):
            path = []
            while n is not None:
                path.append(n)
                n = before[n]
            return path[::-1]
        for m in graph.uses[n] | graph.says[n]:
            if m not in before:
                before[m] = n
                queue.append(m)
    return []


# ---- The answer

ALL_OF = {"tools/build.sh": "how everything is built", "tools/pack.py": "how the phone's page gets into the app"}
WEB = "src/phone/web/"
UNIT_OF = {"tools/test.sh": "how the unit tests are run"}
DRIVES_OF = {"tools/drive.sh": "how the drives are run"}
SIZES = re.compile(r"^theme::(HAIR|TIGHT|NEAR|APART|EDGE|USUAL|TEXT)$")


class Answer:
    def __init__(self):
        # Why all of both, all unit tests, all drives.
        self.all, self.all_units, self.all_drives, self.notes = [], [], [], []
        self.changed, self.units, self.count = [], [], 0
        self.near, self.maybe, self.eyes = [], [], []
        # Nothing differs but what is said: no picture is needed.
        self.is_words = False
        # All drives that check something, whatever changed.
        self.checks = []


def pick(new, old, others=(), notes=(), page=""):
    """`new` and `old`: path -> source of all .rt files. `others`: other paths that changed. `page`: what differs in the phone's page, as git says it."""
    it = Answer()
    it.notes += notes
    # The phone's page is a source that the build makes: app.js is `web::APP_JS`.
    # A translation is looked at by `tools/words.py check`, and by the tests that measure whether it has room. No drive is for that.
    is_only_words = new == old and all(path.startswith(("words/", "docs/")) for path in others)
    pages = {re.sub(r"\W", "_", os.path.basename(path)).upper() for path in others if path.startswith(WEB)}
    if pages:
        new = {**new, "src/phone/web.rt": "".join(f"pub const {name}: u8 = 1;\n" for name in sorted(pages))}
    graph = Graph(new, it.notes)
    items, modules = graph.items, graph.modules
    drives = drives_of(graph, new)
    it.checks = sorted(set(drives) - set(NO_CHECK))
    was = modules_of(old)
    changed, gone, touched, words, said, others_too = set(), set(), set(), set(), set(), False
    for path in sorted(set(new) | set(old)):
        if new.get(path) == old.get(path):
            continue
        if path.startswith(("src/win/", "examples/win/")) and WINDOWS not in it.notes:
            it.notes.append(WINDOWS)
        module = modules.get(path) or was.get(path) or ""
        before = Reader(path, module, old[path], []).items if path in old else []
        after = Reader(path, module, new[path], []).items if path in new else []
        ids, lost = compare(before, after)
        ids = {id for id in ids if not id.endswith(("::use", "::mod"))}
        if path == "src/lib.rt":
            if any(not id.endswith("::mod") for id in ids | lost):
                it.all.append("src/lib.rt has more than its list of modules")
            continue
        if path.startswith("src/"):
            for one, other in (before, after), (after, before):
                words |= {text for i in one if i.id in ids or i.id in lost for text in i.texts} - {text for i in other for text in i.texts}
            for id in ids:
                if is_said_alone([i for i in before if i.id == id], [i for i in after if i.id == id]):
                    said.add(id)
        changed |= ids
        others_too |= not ids <= said
        gone |= {id for id in lost if not id.endswith(("::use", "::mod"))}
    for path in others:
        if path in ALL_OF:
            it.all.append(f"{path}: {ALL_OF[path]}")
        elif path in UNIT_OF:
            it.all_units.append(f"{path}: {UNIT_OF[path]}")
        elif path in DRIVES_OF:
            it.all_drives.append(f"{path}: {DRIVES_OF[path]}")
        elif path.startswith(("src/", "resources/")):
            name = os.path.basename(path)
            name = "web/" + name if path.startswith(WEB) else name
            users = {i.id for i in items if any(name in text for text in i.texts)}
            changed |= users
            if not users and not path.startswith(WEB):
                it.notes.append(f"{path} is named in no source: look yourself for what shows it")
        elif path.startswith("words/") and not is_only_words:
            # Which test looks at a translation isn't to be seen, but it has to choose the language.
            changed |= {i.id for i in items if i.test and any(text.startswith(('"ko"', '"en-XA"')) for text in i.texts)}
        elif path.startswith("examples/"):
            name = os.path.basename(path)
            changed |= {i.id for i in items if i.module.startswith("@") and any(name in text for text in i.texts)}
    for id in sorted(changed):
        if SIZES.match(id):
            it.all.append(f"{id}: a size that everything is laid out by")
    # What is gone was used by others, which had to change too. Only what a type does by itself goes unsaid.
    for id in gone:
        if "::<" in id:
            changed.add(id.split("::<")[0])
        touched.add(id.rsplit("::", 1)[0])
    start = {n for id in changed for n in graph.by_id.get(id, ())}
    in_tests = lambda n: "tests" in items[n].module.split("::")
    real = {n for n in start if not in_tests(n) and not items[n].module.startswith("@")}
    it.changed = sorted({shown(items[n].id) for n in start})
    touched |= {items[n].module for n in real}
    touched = {m for m in touched if m in graph.mods and not m.startswith("@")}
    it.modules = sorted(touched)

    # The unit tests: whatever reaches a change.
    # Those that measure all languages are reached by a translation as well.
    measuring = {n for id in MEASURES for n in graph.by_id.get(id, ())} if any(path.startswith("words/") for path in others) else set()
    back, reached, queue = graph.users(), start | measuring, deque(start | measuring)
    while queue:
        for m in back[queue.popleft()]:
            if m not in reached:
                reached.add(m)
                queue.append(m)
    tests = [n for n, i in enumerate(items) if i.test and not i.module.startswith("@")]
    it.count = len(tests)
    near = lambda n: items[n].module.split("::tests")[0] in touched
    if start or touched or it.all or measuring:
        it.units = sorted(f"battle::{items[n].id}" for n in tests if it.all or n in reached or near(n) or items[n].module == "words::tests" and not is_only_words)

    # The drives.
    if start or it.all:
        # Other words don't change what the app does, and whether they have room is measured: only a drive that looks for them is near.
        rank(it, graph, drives, {n for n in real if items[n].id not in said}, start, words, spoken(graph, drives, page, pages))
    it.is_words = is_only_words and bool(measuring) or bool(said) and not others_too and not gone and not it.all
    return it


# The nearest so many are run, if they are about a change at least as much as drives are on average, and besides them every drive that has
# this part of all attention to one of the changes: nobody else would see it. The numbers are those that found most of the drives which
# 90 commits changed together with src/, docs/WHY.md 130.
MOST, NEAR, OWN = 6, 1.0, 0.4
# What a unit test calls to lay a page out in every language and to measure it: src/fit.rt.
MEASURES = ("fit::everywhere",)


def plain(text):
    """What a person reads of a literal, without quotes, or nothing if it is no words: a selector, a path, a format."""
    text = text[text.find('"') + 1:text.rfind('"')] if '"' in text else ""
    return text if len(text) >= 4 and "\\0" not in text and "/" not in text and re.search(r"[^\W\d_]{3}|[\uac00-\ud7a3]{2}", text) else ""


def measure(graph, drives, real, words):
    """(parts, names, texts): for each change its module and how much of all attention to it comes from which drive; the drives that are
    called as a changed module is; and for each drive the changed texts that it looks for."""
    items = graph.items
    seen = attention(graph, drives)
    parts = []
    for c in sorted(real):
        here = {d: seen[d][c] for d in drives if c in seen[d]}
        if here:
            # A drive with many parts counts once.
            most = defaultdict(float)
            for d, it in here.items():
                most[d.split()[0]] = max(most[d.split()[0]], it)
            all = sum(most.values())
            parts.append((items[c].module, {d: it / all for d, it in here.items()}))
    # `drive` is the tool that all of them are made with, and the name of the first of them.
    named = set()
    for c in real:
        module = items[c].module
        named |= {module.replace("::", "_"), module.split("::")[0]}
    has = defaultdict(set)
    words = {text for text in map(plain, words) if text}
    if words:
        joined = "\n".join(words)
        for d, those in drives.items():
            has[d] = {text for n in those for text in map(plain, items[n].texts) if text and (text in words or len(text) >= 10 and text in joined)}
        often = defaultdict(int)
        for texts in has.values():
            for text in texts:
                often[text] += 1
        has = {d: {text for text in texts if often[text] <= 4} for d, texts in has.items()}
    named.discard("drive")
    return parts, {d for d in drives if d.replace(" ", "_") in named}, {d: it for d, it in has.items() if it}


def spoken(graph, drives, page, pages):
    """Drive -> the names in the changed lines of the phone's page, and of the functions around them, that few parts say in what they have
    the page do. The page is one constant for all else here, so without this any change of it would be near to the same few."""
    if not pages:
        return {}
    lines = [line[1:] if line[0] in "+-" else line.split("@@")[-1] for line in page.split("\n") if re.match(r"[+-](?!\+\+|--)|@@", line)]
    names = set(re.findall(r"[A-Za-z_][\w-]{3,}", "\n".join(re.sub(r"^\s*(//|/?\*).*", "", line) for line in lines)))
    those = {d: them for d, them in drives.items() if d not in NO_CHECK and d.startswith("phone_")}
    said = {d: names & set(re.findall(r"[A-Za-z_][\w-]{3,}", "\n".join(text for n in them for text in graph.items[n].texts))) for d, them in those.items()}
    often = defaultdict(int)
    for them in said.values():
        for name in them:
            often[name] += 1
    out = {d: {name for name in them if often[name] <= 4} for d, them in said.items()}
    # `chat.js` is what `phone_page chat` is about, and the drive without a word goes through all of the page.
    for d in those:
        out[d] |= {it for it in pages if it.lower() == d.split()[-1] + "_js"} | ({"the page"} if d == "phone_page" else set())
    return {d: them for d, them in out.items() if them}


def weigh(parts, names, has, drives, said=()):
    """Drive -> how much more it is about what changed than drives are on average."""
    out, count = {}, len({d.split()[0] for d in drives})
    for d in drives:
        mine = [part.get(d, 0.0) for _, part in parts] or [0.0]
        out[d] = sum(mine) / len(mine) * count + 2 * max(mine) + 4 * (d in names) + min(len(has.get(d, ())), 5)
    if said:
        # All parts have the whole page in them, which says nothing about one of them.
        for d in out:
            if d.startswith("phone_page"):
                out[d] = min(out[d], 1.0) + 6 * min(len(said.get(d, ())), 5)
    return out


def changed_itself(graph, drives, start):
    """The drives that changed themselves. Of what more than MOST parts of one drive use, such as how a browser is pressed, a few are enough:
    the drive without a word, and those that do the least beside it."""
    out = set()
    for n in start:
        module, using = graph.items[n].module, defaultdict(list)
        for d, those in drives.items():
            if n in those or f"@{d}" in graph.common.get(module, ()):
                using[d.split()[0]].append(d)
        for name, them in using.items() if module.startswith("@") else ():
            them = sorted(set(them) - set(NO_CHECK), key=lambda d: (d != name, len(drives[d]), d)) or them
            out |= set(them if len(them) <= MOST + 1 else them[:MOST + 1])
    return out


def rank(it, graph, drives, real, start, words, said=()):
    items = graph.items
    own = changed_itself(graph, drives, start)
    parts, names, has = measure(graph, drives, real, words)
    much = weigh(parts, names, has, drives, said)
    sole = {d for _, part in parts for d, it in part.items() if it >= OWN}
    count = 0
    for d in sorted(drives, key=lambda d: (d not in own, -much[d], d)):
        mine = d in own
        if not (mine or much[d] > 0):
            continue
        path = way(graph, drives[d], real) if not mine else []
        whys = ["is changed itself"] if mine else []
        if path:
            whys.append(f"{shown(items[path[-1]].id)}, {len(path) - 1} step{'s' * (len(path) != 2)}")
        if d in has:
            whys.append(f'looks for "{min(has[d], key=lambda text: (len(text), text))}"')
        if d in names and not mine:
            whys.append("has its name")
        if d in said:
            whys.append(f"says {', '.join(sorted(said[d])[:3])}")
        row = (d, "; ".join(whys), much[d])
        if d in NO_CHECK:
            it.eyes.append(row)
        elif mine or d in sole or much[d] >= NEAR and count < MOST:
            it.near.append(row)
            count += not mine
        else:
            it.maybe.append(row)


# ---- Where the sources come from

def git(*words, raw=False):
    out = subprocess.run(["git", "-C", HERE, *words], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if out.returncode:
        raise RuntimeError(f"git {' '.join(words[:2])}: {out.stderr.decode(errors='replace').strip()}")
    return out.stdout if raw else out.stdout.decode()


def at_commit(rev):
    """All sources as they were."""
    files = {}
    with tarfile.open(fileobj=io.BytesIO(git("archive", rev, "src", "examples", raw=True))) as tar:
        for it in tar:
            if it.isfile() and it.name.endswith(".rt"):
                files[it.name] = tar.extractfile(it).read().decode()
    return files


def on_disk(notes):
    files = {}
    for top in ("src", "examples"):
        for at, _, names in os.walk(os.path.join(HERE, top)):
            for name in names:
                path = os.path.relpath(os.path.join(at, name), HERE)
                # Made by the build from what is in src/phone/web.
                if name.endswith(".rt") and path != "src/phone/web.rt":
                    try:
                        with open(os.path.join(HERE, path), encoding="utf-8") as it:
                            files[path] = it.read()
                    except (OSError, UnicodeDecodeError) as why:
                        notes.append(f"{path} can't be read ({why})")
    return files


def engines():
    """The terminal and the sessions are built from checkouts beside this one."""
    for name in ("tarae", "yeoul"):
        usual = os.path.join(HERE, "..", name)
        at = os.environ.get(name.upper(), usual)
        if os.path.realpath(at) != os.path.realpath(usual):
            yield f"{name} is that of {at}"


def main(words):
    began = time.time()
    options = {it for it in words if it.startswith("--")}
    words = [it for it in words if not it.startswith("--")]
    notes, everything = [], list(engines())
    if "--at" in options:
        rev, base = words[0], words[1] if len(words) > 1 else words[0] + "^"
        new, old = at_commit(rev), at_commit(base)
        paths = git("diff", "--name-only", base, rev).split("\n")
        page = git("diff", "-U0", base, rev, "--", WEB)
    else:
        base = git("merge-base", words[0] if words else "main", "HEAD").strip()
        paths = git("diff", "--name-only", "--no-renames", base).split("\n") + git("ls-files", "--others", "--exclude-standard").split("\n")
        page = git("diff", "-U0", base, "--", WEB)
        new = on_disk(notes)
        old = {path: source for path, source in new.items() if path not in paths}
        there = set(git("ls-tree", "-r", "--name-only", base, "src", "examples").split("\n"))
        for path in paths:
            if path.endswith(".rt") and path in there:
                old[path] = git("show", f"{base}:{path}")
    others = [path for path in paths if path and not (path.endswith(".rt") and path.startswith(("src/", "examples/")))]
    it = pick(new, old, others, notes, page)
    it.all += everything
    if any("can't be read" in note or "isn't read well" in note for note in it.notes):
        it.all.append("not all could be read")
    if "--unit" in options or "--drives" in options:
        for note in it.notes:
            print(f"affected.py: {note}", file=sys.stderr)
        whys = it.all + (it.all_units if "--unit" in options else it.all_drives)
        for why in whys:
            print(f"affected.py: all, as {why}", file=sys.stderr)
        rows = it.units if "--unit" in options else [row[0] for row in it.near]
        if "--every" in options:
            rows = it.checks
            for why in dict.fromkeys(NO_CHECK.values()):
                left = ", ".join(name for name, its in NO_CHECK.items() if its == why)
                print(f"affected.py: not among all, as it {why}: {left}", file=sys.stderr)
            print(f"affected.py: not among all: {WINDOWS}", file=sys.stderr)
        # Of the drives the near ones too, as all of them take half an hour.
        rows = ["all"] * bool(whys) + rows * ("--unit" not in options or not whys)
        if rows:
            print("\n".join(rows))
        return
    if not (it.changed or it.all or it.all_units or it.all_drives or it.modules or it.units):
        print("nothing that a test could notice differs from", base[:12])
    names = ", ".join(it.changed[:12]) + (f" and {len(it.changed) - 12} more" if len(it.changed) > 12 else "")
    if names:
        print(f"changed: {names}")
    for what, whys in ("ALL", it.all), ("ALL unit tests", it.all_units), ("ALL drives", it.all_drives):
        for why in whys:
            print(f"{what}: {why}")
    for note in it.notes:
        print(f"note: {note}")
    print(f"unit tests: {it.count if it.all or it.all_units else len(it.units)} of {it.count}   tools/test.sh")
    if it.is_words:
        print("only words differ: the unit tests measure whether they have room, and no picture is needed (docs/WHY.md 272)")
    if it.near:
        print("run these drives:   tools/drive.sh --affected")
        for d, why, lift in it.near:
            print(f"  {d:16} {why}")
    rest = it.maybe if "--all" in options else it.maybe[:6]
    if rest:
        print("maybe:")
        for d, why, lift in rest:
            print(f"  {d:16} {why}")
        if len(it.maybe) > len(rest):
            print(f"  and {len(it.maybe) - len(rest)} further away (--all)")
    if it.eyes and "--all" in options:
        print("for eyes and for measuring: " + ", ".join(row[0] for row in it.eyes))
    if "--time" in options:
        print(f"{time.time() - began:.2f} s")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (RuntimeError, OSError, IndexError) as why:
        # Whoever asks for names gets all of them then.
        print(f"affected.py: all, as {why}", file=sys.stderr)
        if "--unit" in sys.argv or "--drives" in sys.argv:
            print("all")
        sys.exit(0 if "--unit" in sys.argv or "--drives" in sys.argv else 1)
