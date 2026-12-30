#!/usr/bin/env python3
"""names.py: whether what battle for Windows and for Linux is made of asks only for names that are there, from the text of the sources alone.

  tools/names.py                 both. Says what is missing and fails, or is silent. tools/test.sh runs it
  tools/names.py windows|linux   one of them
  tools/names.py --at REV        as if REV were checked out
  tools/names.py --count         also how much was looked at

Those two are built of the Mac's files that know no system, with others in the place of the rest (tools/win/build.sh, tools/linux/build.sh).
A shared file that asks for a name which only the Mac's has builds here and nowhere else, and the compiler here can't build for there.

It says only what is certain: a module, an item, a variant or a function of a type that is missing or private there, by its path; a function that
takes more or fewer than it is given; and `Type { ... }` with other fields than the type has there. It is silent about what it can't tell: other
crates, what a macro makes, methods and fields of a value, and whether the types fit. Tests aren't looked at. docs/WHY.md W199.
"""
import io
import os
import re
import subprocess
import sys
import tarfile
from bisect import bisect_right
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from affected import binds, blank, implements  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIN, LINUX = "tools/win/build.sh", "tools/linux/build.sh"

ATTRIBUTE = re.compile(r"\s*#(!?)\s*(?=\[)")
TEST = re.compile(r"\[\s*(?:cfg\s*\(\s*(?:all\s*\(\s*)?test\b|test\s*\])")
SPACE = re.compile(r"\s*")
HEAD = re.compile(r'''(?:(pub\b(?:\s*\(([^)]*)\))?)\s+)?
    (?:(?:default|unsafe|async|const(?=\s+(?:fn|unsafe|async|extern)\b)|extern(?:\s*"\s*")?(?=\s+(?:unsafe\s+)?fn\b))\s+)*
    (?:(fn|struct|enum|union|trait|impl|type|const|static|mod|use|extern|macro_rules(?=\s*!))\b|([A-Za-z_]\w*)(?=\s*!))\s*!?\s*(?:mut\s+)?([A-Za-z_]\w*)?''', re.X)
STOP = re.compile(r"[(\[{;]")
STEP = re.compile(r"[(\[{},;]")
BRACKET = re.compile(r"[(){}\[\]]")
VARIANT = re.compile(r"\s*([A-Za-z_]\w*)")
PATH = re.compile(r"(?<![\w:$'])(\$?[A-Za-z_]\w*)((?:\s*::\s*[A-Za-z_]\w*)+)(?!\s*!(?!=)|\w)")
CALL = re.compile(r"\s*\(")
LITERAL = re.compile(r"(?<![\w:$'])((?:[A-Za-z_]\w*\s*::\s*)*[A-Z]\w*)\s*(?=\{)")
# `-> Type { it }` is a function that gives one.
GIVES = re.compile(r"->\s*(?:&\s*(?:'\w+\s+)?(?:mut\s+)?)?(?:dyn\s+|impl\s+)?$")
FIELD = re.compile(r"\s*(?:pub\b(?:\s*\([^)]*\))?\s*)?(?:ref\s+)?(?:mut\s+)?([A-Za-z_]\w*)\s*(?::(?!:)|$)")
PART = re.compile(r"->|=>|[(\[{<>|,]")
LOCAL_USE = re.compile(r"\buse\s+([^;]+);")
LOCAL_ITEM = re.compile(r"\b(?:fn|struct|enum|union|trait|type|const|static|mod)\s+([A-Za-z_]\w*)")
BARE = re.compile(r"(?<![\w.:$'])([A-Za-z_]\w*)(?=\s*(\()|\b)(?!\s*(?:::|:(?!:)|!(?!=)))")
WORD = re.compile(r"[A-Za-z_]\w*")
INCLUDE = re.compile(r'\binclude_(?:str|bytes)!\(\s*"([^"]+)"')
# What a type may have from a trait of the standard library without a word of it in the source.
GIVEN = set("""borrow borrow_mut clamp clone clone_from cmp default eq fmt from from_iter from_str ge gt hash into into_iter le lt max min ne next
partial_cmp to_owned to_string try_from try_into type_id""".split())
PLAIN = ("struct", "enum", "union")


class Item:
    __slots__ = ("name", "kind", "scope", "file", "line", "inside")

    def __init__(self, name, kind, scope, file, line, inside=None):
        """`scope`: the module that may see it with all below, or None for everyone. `inside`: the variants, the fields, how many arguments, or
        the path of an import."""
        self.name, self.kind, self.scope, self.file, self.line, self.inside = name, kind, scope, file, line, inside


class Module:
    def __init__(self, name, file):
        self.name, self.file = name, file
        self.items, self.globs, self.refs, self.bare, self.literals, self.made = defaultdict(list), [], [], [], [], set()


class Missing:
    def __init__(self, module, name, why="", kind=""):
        self.module, self.name, self.why, self.kind = module, name, why, kind


def is_in(module, scope):
    return scope is None or module == scope or module.startswith(scope + "::") or scope == "" and not module.startswith("@")


def join(module, name):
    return f"{module}::{name}" if module else name


class Tree:
    """The modules that a compiler would find from `src/lib.rt`. `files`: path -> source, and `origin`: path -> where that file is in the repository."""

    def __init__(self, files, origin=None, crate="battle", mains=()):
        self.files, self.origin, self.crate = files, origin or {}, crate
        self.modules, self.gone, self.waiting = {}, [], {}
        self.of_type, self.traits, self.macros, self.lines = defaultdict(lambda: defaultdict(list)), {}, defaultdict(set), 0
        self.memo = {}
        self.read("", "src/lib.rt", "src")
        for path in mains:
            # Beside each other, and each a crate of its own.
            self.read("@" + path, path, os.path.dirname(path))

    def all(self):
        while self.waiting:
            self.wake(next(iter(self.waiting)))
        return self.modules

    def wake(self, name):
        """The module, whose file is read the first time that it is asked for."""
        if name not in self.modules and name:
            self.wake(name.rpartition("::")[0])
            if name in self.waiting:
                self.read(name, *self.waiting.pop(name))
        return self.modules.get(name)

    def real(self, path):
        return self.origin.get(path, path)

    # ---- Reading

    def read(self, name, path, folder):
        module = self.modules[name] = Module(name, path)
        source = self.files[path]
        self.lines += source.count("\n")
        code, _ = blank(source)
        file = File(self, path, folder, code, source)
        if file.is_broken:
            # Nothing can be told of it.
            module.globs.append(None)
            return
        file.part(module, 0, len(file.code), folder)

    # ---- Looking up

    def lookup(self, module, name, before, by, seen=()):
        """What `name` is in `module` for one who stands in `by`: ("mod", name), an Item, None if that can't be told, or Missing.
        `before`: it stands before `::`, so of a function and a module with one name it is the module."""
        key = (module, name, before, by)
        if key in self.memo:
            return self.memo[key]
        if key in seen:
            return Missing(module, name)
        here = self.wake(module)
        if here is None:
            return None
        found = self.look(here, name, before, by, seen + (key,))
        if not seen or not isinstance(found, Missing):
            self.memo[key] = found
        return found

    def look(self, here, name, before, by, seen):
        hidden = None
        for it in here.items.get(name, ()):
            if before and it.kind in ("fn", "const", "static", "macro"):
                continue
            if not is_in(by, it.scope):
                hidden = it
            elif it.kind == "mod":
                return ("mod", join(here.name, name))
            elif it.kind == "use":
                at = self.resolve(here.name, it.inside, before, seen)
                # What is wrong with it is said where it stands.
                return None if isinstance(at, Missing) else at
            else:
                return it
        if name in here.made:
            return None
        unsure = False
        for glob in here.globs:
            if glob is None:
                unsure = True
                continue
            path, scope, _ = glob
            if not is_in(by, scope):
                continue
            at = self.resolve(here.name, path, True, seen)
            if isinstance(at, tuple):
                found = self.lookup(at[1], name, before, here.name, seen)
                if found is None:
                    unsure = True
                elif not isinstance(found, Missing):
                    return found
            elif isinstance(at, Item) and at.kind == "enum":
                if name in at.inside:
                    return at
            else:
                unsure = True
        if unsure:
            return None
        return Missing(here.name, name, "private" if hidden else "")

    def resolve(self, module, path, before=False, seen=()):
        """What a path is for one who stands in `module`."""
        root = module.split("::")[0] if module.startswith("@") else ""
        at, rest = None, path
        if path[0] in ("crate", "$crate"):
            at, rest = ("mod", root), path[1:]
        elif path[0] == self.crate and root:
            at, rest = ("mod", ""), path[1:]
        elif path[0] == "self":
            at, rest = ("mod", module), path[1:]
        while rest and rest[0] == "super":
            above = (at[1] if at else module)
            if above == root:
                return None
            at, rest = ("mod", above.rpartition("::")[0]), rest[1:]
        if at is None:
            at, rest = self.lookup(module, path[0], len(path) > 1 or before, module, seen), path[1:]
            if isinstance(at, Missing):
                # Another crate, a type of the language, a parameter: or it is missing, which `bare` finds.
                return None
        for n, name in enumerate(rest):
            if at is None or isinstance(at, Missing):
                return at
            if isinstance(at, tuple):
                at = self.lookup(at[1], name, before or n + 1 < len(rest), module, seen)
            else:
                return self.of(at, name, module) if n + 1 == len(rest) else None
        return at

    def of(self, type, name, by):
        """A variant or an associated item, `Type::name`."""
        if type.kind not in PLAIN or name in GIVEN or type.kind == "enum" and name in type.inside:
            return None
        self.all()
        found = self.of_type[type.name].get(name)
        if found is None:
            traits = self.of_type[type.name].get("", ())
            if any(name in self.traits.get(it, ()) for it in traits) or name in self.macros[""]:
                return None
            return Missing(type.name, name, kind="type")
        if not any(is_in(by, it.scope) for it in found):
            return Missing(type.name, name, "private", "type")
        return found[0] if len(found) == 1 else None

    # ---- Asking

    def missing(self):
        """(Missing, path as it is written, file, line) for each place that asks for what isn't there."""
        every = sorted(self.all())
        for file, line, name in self.gone:
            yield Missing("", name, "file"), name, file, line
        for name in every:
            module = self.modules[name]
            for path, line, file, local, given in module.refs:
                if path[0] in local:
                    continue
                at = self.resolve(name, path)
                if isinstance(at, Missing):
                    yield at, "::".join(path), file, line
                elif given is not None and isinstance(at, Item) and at.kind == "fn" and at.inside not in (None, given):
                    yield Missing("", "::".join(path), f"takes {at.inside}, not {given}"), "::".join(path), file, line
            for path, line, fields, is_open in module.literals:
                at = self.resolve(name, path) if len(path) > 1 else self.lookup(name, path[0], False, name)
                if isinstance(at, Item) and at.kind == "struct" and at.inside is not None:
                    more, fewer = fields - at.inside, set() if is_open else at.inside - fields
                    if more or fewer:
                        why = " and ".join([f"has no field `{it}`" for it in sorted(more)] + [f"has a field `{it}`, which isn't given" for it in sorted(fewer)])
                        yield Missing("", "::".join(path), why), "::".join(path), module.file, line

    def given(self):
        """Calls without a path, of what `use` brought."""
        for name, module in sorted(self.all().items()):
            for word, line, given in module.bare:
                at = given is not None and self.lookup(name, word, False, name)
                if isinstance(at, Item) and at.kind == "fn" and at.inside not in (None, given):
                    yield Missing("", word, f"takes {at.inside}, not {given}"), word, module.file, line

    def bare(self, other, shared):
        """Names without a path, which `use super::*` brings: those of a shared file that `other`, the Mac's, has there and this one hasn't."""
        for name, module in sorted(self.all().items()):
            if module.file not in shared or not any(module.globs) or not other.wake(name):
                continue
            for word, line, _ in module.bare:
                if isinstance(self.lookup(name, word, False, name), Missing):
                    at = other.lookup(name, word, False, name)
                    if isinstance(at, (tuple, Item)):
                        yield Missing(name, word), word, module.file, line


class File:
    def __init__(self, tree, path, folder, code, source):
        self.tree, self.path = tree, path
        self.breaks = [it.start() for it in re.finditer("\n", source)]
        self.ends, stack = {}, []
        self.is_broken = False
        for it in BRACKET.finditer(code):
            if it.group() in "([{":
                stack.append(it.start())
            elif not stack:
                self.is_broken = True
                return
            else:
                self.ends[stack.pop()] = it.start()
        if stack:
            self.is_broken = True
            return
        self.code = self.without_tests(code)
        for it in INCLUDE.finditer(source):
            if self.code[it.start()] == " " or code[it.start()] == " ":
                continue
            at = os.path.normpath(os.path.join(os.path.dirname(path), it.group(1)))
            if at not in tree.files:
                tree.gone.append((path, self.line(it.start()), it.group(1)))

    def line(self, at):
        return bisect_right(self.breaks, at - 1) + 1

    def after(self, at, kind=None):
        """Where the item that begins at `at` ends."""
        blocks = kind in ("fn", "struct", "enum", "union", "trait", "impl", "mod", "extern", "macro", "macro_rules")
        while True:
            it = STEP.search(self.code, at) if kind is None else STOP.search(self.code, at)
            if not it:
                return len(self.code)
            if it.group() in ",;}":
                return it.end() if it.group() != "}" else it.start()
            at = self.ends[it.start()] + 1
            if blocks and it.group() == "{":
                return at

    def parts(self, at, is_type=False):
        """What is between commas in the brackets that open at `at`, or None if a sign in there may hide one."""
        end, out, depth = self.ends[at], [], 0
        last = at = at + 1
        while True:
            it = PART.search(self.code, at, end)
            if not it:
                break
            word, at = it.group(), it.end()
            if word in "([{":
                at = self.ends[it.start()] + 1
            elif word == "," and not depth:
                out.append(self.code[last:it.start()])
                last = at
            elif word in "<>" and is_type:
                depth += 1 if word == "<" else -1
            elif word in "<|":
                return None
        return [part for part in out + [self.code[last:end]] if part.strip()]

    def takes(self, at):
        """How many arguments the function has whose name ends at `at`."""
        depth = 0
        while True:
            it = re.compile(r"->|[(\[{<>;]").search(self.code, at)
            if not it or it.group() in "{;":
                return None
            if it.group() in "([":
                if not depth and it.group() == "(":
                    return len(self.parts(it.start(), True))
                at = self.ends[it.start()] + 1
                continue
            depth += {"<": 1, ">": -1}.get(it.group(), 0)
            at = it.end()

    def without_tests(self, code):
        self.code, out, last = code, [], 0
        for it in re.finditer(r"#(!?)\s*(?=\[)", code):
            if it.start() < last or not TEST.match(code, it.end()):
                continue
            if it.group(1):
                return re.sub(r"[^\n]", " ", code)
            at = self.ends[it.end()] + 1
            while True:
                more = ATTRIBUTE.match(code, at)
                if not more:
                    break
                at = self.ends[more.end()] + 1
            head = HEAD.match(code, SPACE.match(code, at).end())
            end = self.after(at, head.group(3) if head else None)
            out.append(code[last:it.start()])
            out.append(re.sub(r"[^\n]", " ", code[it.start():end]))
            last = end
        out.append(code[last:])
        return "".join(out)

    def scope(self, module, found):
        """Who may see it, from `pub` and what is in its brackets."""
        if not found.group(1):
            return module.name
        inside = (found.group(2) or "").split()
        root = module.name.split("::")[0] if module.name.startswith("@") else ""
        if not inside:
            return None
        if inside[0] == "super":
            return module.name.rpartition("::")[0]
        return root if inside[0] == "crate" else module.name if inside[0] == "self" else None

    def part(self, module, at, end, folder, owner=None, scopes=None):
        """The items between two places. `owner`: those of an `impl` of that type."""
        code, tree, exported = self.code, self.tree, False
        while at < end:
            attribute = ATTRIBUTE.match(code, at, end)
            if attribute:
                exported |= code.startswith("macro_export", attribute.end() + 1)
                at = self.ends[attribute.end()] + 1
                continue
            at = SPACE.match(code, at, end).end()
            if at >= end:
                return
            head = HEAD.match(code, at, end)
            if not head:
                if code[at] != ";":
                    # A form that this doesn't know. It may be anything.
                    module.globs.append(None)
                    module.made.update(WORD.findall(code[at:end]))
                    return
                at += 1
                continue
            kind, macro, name = head.group(3), head.group(4), head.group(5)
            start = head.start(3) if kind else head.start(4)
            to = min(self.after(head.end() if kind not in ("impl", "use", "extern") else head.end(3), kind or "macro"), end)
            line, scope = self.line(start), self.scope(module, head)
            if macro:
                words = set(WORD.findall(code[head.end(4):to]))
                module.made |= words | tree.macros[macro]
                tree.macros[""] |= words | tree.macros[macro]
                self.asks(module, start, to)
            elif kind == "use":
                for path, other, where in self.tree_of(head.end(3), to - 1):
                    line = self.line(where)
                    module.refs.append((path[:-1] if other == "*" else path, line, self.path, (), None))
                    if other == "*":
                        module.globs.append((path[:-1], scope, line))
                    elif other != "_":
                        module.items[other].append(Item(other, "use", scope, self.path, line, path))
            elif kind == "mod":
                module.items[name].append(Item(name, "mod", scope, self.path, line))
                inside, below = join(module.name, name), os.path.join(folder, name)
                if code[to - 1] == "}":
                    it = tree.modules[inside] = Module(inside, self.path)
                    self.part(it, code.index("{", head.end()) + 1, to - 1, below)
                else:
                    named = re.search(r'#\[path\s*=\s*"([^"]+)"', code[at:start])
                    for path in (below + ".windows.rt", below + ".rt", below + ".rs", below + "/mod.rt", below + "/mod.rs"):
                        if path in tree.files:
                            tree.waiting[inside] = (path, below)
                            break
                    else:
                        if not named:
                            tree.gone.append((self.path, line, below + ".rt"))
                        module.items[name][-1].kind = "use"
                        module.items[name][-1].inside = ["?"]
            elif kind == "impl":
                brace = code.find("{", start, to)
                kin, trait = implements(code[start:brace])
                if trait:
                    tree.of_type[kin][""].append(trait)
                self.part(module, brace + 1, to - 1, folder, kin, trait)
                self.asks(module, start, to)
            elif kind == "extern":
                brace = code.find("{", start, to)
                for it in re.finditer(r"(pub\b(?:\s*\(([^)]*)\))?)?\s*(?:unsafe\s+)?\bfn\s+(\w+)", code[brace:to] if brace >= 0 else ""):
                    module.items[it.group(3)].append(Item(it.group(3), "fn", self.scope(module, it), self.path, self.line(brace + it.start(3))))
            elif kind == "macro_rules":
                words = set(WORD.findall(code[head.end():to]))
                tree.macros[name] |= words
                for one in {module.name, module.name.split("::")[0] if module.name.startswith("@") else ""} if exported else {module.name}:
                    tree.modules[one].items[name].append(Item(name, "macro", None, self.path, line))
                for it in PATH.finditer(code, head.end(), to):
                    if it.group(1) in ("crate", "$crate"):
                        module.refs.append(([it.group(1)] + WORD.findall(it.group(2)), self.line(it.start()), self.path, (), None))
            elif owner:
                tree.of_type[owner][name].append(Item(name, kind, None if scopes else scope, self.path, line, self.takes(head.end()) if kind == "fn" else None))
            else:
                inside = None
                if kind == "enum":
                    inside = self.variants(code.index("{", head.end()) + 1, to - 1)
                elif kind == "fn":
                    inside = self.takes(head.end())
                elif kind == "struct" and code[to - 1] == "}":
                    inside = {it.group(1) for it in (FIELD.match(re.sub(r"#\s*\[[^]]*\]", "", part)) for part in self.parts(self.block(head.end(), to), True)) if it}
                elif kind == "trait":
                    tree.traits[name] = set(re.findall(r"\b(?:fn|const|type)\s+(\w+)", code[start:to]))
                if name and name != "_":
                    module.items[name].append(Item(name, kind, scope, self.path, line, inside))
                self.asks(module, start, to)
            at, exported = to, False

    def block(self, at, to):
        while True:
            it = STOP.search(self.code, at, to)
            if it.group() == "{":
                return it.start()
            at = self.ends[it.start()] + 1

    def variants(self, at, end):
        out = set()
        while at < end:
            attribute = ATTRIBUTE.match(self.code, at, end)
            if attribute:
                at = self.ends[attribute.end()] + 1
                continue
            it = VARIANT.match(self.code, at, end)
            if not it:
                break
            out.add(it.group(1))
            at = self.after(it.end())
        return out

    def tree_of(self, at, end, before=()):
        """`a::{b, c as d}` -> ([a, b], b, where), ([a, c], d, where)."""
        path, where = list(before), at
        while at < end:
            it = re.compile(r"\s*(::|[A-Za-z_]\w*|[*{,])").match(self.code, at, end)
            if not it:
                return
            word, at = it.group(1), it.end()
            if word == "{":
                inside, last = at, self.ends[at - 1]
                while inside < last:
                    to = min(self.after(inside), last)
                    yield from self.tree_of(inside, to - (self.code[to - 1] == ","), path)
                    inside = to
                return
            if word == "*":
                yield path + ["*"], "*", it.start(1)
                return
            if word == "as":
                other = WORD.search(self.code, at, end).group()
                yield path, other, where
                return
            if word not in ("::", ","):
                where = it.start(1)
                if word == "self" and path:
                    other = re.compile(r"\s*as\s+(\w+)").match(self.code, at, end)
                    yield path, other.group(1) if other else path[-1], where
                    return
                path.append(word)
        if len(path) > len(before):
            yield path, path[-1], where

    def asks(self, module, at, end):
        """The paths in an item, and what it names itself."""
        text = self.code[at:end]
        head = HEAD.match(self.code, at, end)
        local = set(LOCAL_ITEM.findall(text[head.end() - at if head else 0:]))
        spans = []
        for it in LOCAL_USE.finditer(text):
            spans.append((it.start(), it.end()))
            for path, other, where in self.tree_of(at + it.start(1), at + it.end(1)):
                module.refs.append((path[:-1] if other == "*" else path, self.line(where), self.path, (), None))
                if other == "*":
                    local.add("*")
                else:
                    local.add(other)
        inside = lambda n: any(a <= n < b for a, b in spans)
        for it in PATH.finditer(text):
            if it.group(1) != "Self" and not inside(it.start()):
                module.refs.append(([it.group(1)] + WORD.findall(it.group(2)), self.line(at + it.start(1)), self.path, local, self.count(at + it.end())))
        if "*" in local:
            return
        # An enum's own variants may have the names of structs.
        for it in () if head and head.group(3) == "enum" else LITERAL.finditer(text):
            path = WORD.findall(it.group(1))
            if path[0] == "Self" or path[0] in local or GIVES.search(text, max(0, it.start() - 60), it.start()):
                continue
            parts = self.parts(at + it.end()) or []
            fields = [FIELD.match(part) for part in parts if not part.strip().startswith("..")]
            if fields and all(fields):
                module.literals.append((path, self.line(at + it.start(1)), {it.group(1) for it in fields}, len(fields) < len(parts)))
        bound = binds(text)
        for it in BARE.finditer(text):
            word = it.group(1)
            if (it.group(2) or word[0].isupper() and len(word) > 1) and word not in bound and word not in local and not inside(it.start()):
                module.bare.append((word, self.line(at + it.start(1)), self.count(at + it.end(1)) if it.group(2) else None))

    def count(self, at):
        """How many arguments are given there, if it is a call."""
        call = CALL.match(self.code, at)
        parts = self.parts(call.end() - 1) if call else None
        return None if parts is None else len(parts)


# ---- What each system is made of

def windows(files):
    """The files as tools/win/build.sh puts them together, and where each is from."""
    script = files[WIN]
    names = re.search(r"^for it in ([\w/ ]+); do$", script, re.M)
    flat = re.search(r"case \$it in (\w+)/\*\) to=\$\{it##\*/\};;", script)
    beside = re.findall(r"^cp -p \$s/(\S+) \$s/win/(\S*)$", script, re.M)
    if not names or not flat:
        sys.exit(f"names.py: can't read in {WIN} which files Windows shares. This has to follow that script")
    out, origin = {}, {}
    for path, source in files.items():
        if path.startswith("src/win/"):
            out["src/" + path[8:]], origin["src/" + path[8:]] = source, path
        elif path.startswith("examples/win/"):
            out[path] = source
    shared = {}
    for name in names.group(1).split():
        shared["src/" + (name.split("/")[-1] if name.startswith(flat.group(1) + "/") else name) + ".rt"] = f"src/{name}.rt"
    for name, folder in beside:
        shared["src/" + folder + (name.split("/")[-1] if folder.endswith("/") or not folder else "")] = "src/" + name
    for to, path in shared.items():
        if path not in files:
            sys.exit(f"names.py: {WIN} copies {path}, and there is no such file")
        out[to], origin[to] = files[path], path
    mains = ["src/main.rt"] + sorted(path for path in out if path.startswith("examples/win/") and re.search(r"^(?:pub )?fn main\b", out[path], re.M))
    return Tree(out, origin, "battle_win", mains), set(shared)


def linux(files):
    out, origin, shared = {}, {}, set()
    for path, source in files.items():
        if path.startswith("src/") and not path.startswith(("src/win/", "src/linux/")):
            out[path] = source
            shared.add(path)
    for path, source in files.items():
        if path.startswith("src/linux/"):
            to = "src/" + path[10:]
            out[to], origin[to] = source, path
            shared.discard(to)
    return Tree(out, origin, "battle", ["src/main.rt"]), shared


def mac(files):
    return Tree({path: source for path, source in files.items() if not path.startswith(("src/win/", "src/linux/", "examples/"))}, crate="battle")


SYSTEMS = {"windows": (windows, "Windows", "src/win", WIN), "linux": (linux, "Linux", "src/linux", LINUX)}


def look(files, system, own=None):
    """What is missing there: [(what is asked for, whether it is private, [(file, line)...], where the Mac has it)]."""
    tree, shared = SYSTEMS[system][0](files)
    own = own or mac(files)
    found = {}
    for it, path, file, line in [*tree.missing(), *tree.given(), *tree.bare(own, shared)]:
        if it.kind == "type" or it.why not in ("", "private"):
            name = f"{it.module}::{it.name}" if it.module else it.name
        else:
            name = "crate::" + join(it.module, it.name) if not it.module.startswith("@") else it.name
        found.setdefault((name, it.why), (it, []))[1].append((tree.real(file), line))
    out = []
    for (name, why), (it, places) in sorted(found.items(), key=lambda one: one[1][1][0]):
        at = None
        if it.kind == "type":
            own.all()
            at = [(one.file, one.line) for one in own.of_type[it.module].get(it.name, ())][:1]
        elif why in ("", "private") and not it.module.startswith("@"):
            here = own.wake(it.module)
            at = [(one.file, one.line) for one in here.items.get(it.name, ())][:1] if here else []
            if here and not at:
                one = own.lookup(it.module, it.name, False, it.module)
                at = [(one.file, one.line)] if isinstance(one, Item) else []
        out.append((name, why, sorted(set(places)), at[0] if at else None))
    return out, tree


def say(system, found):
    _, title, folder, script = SYSTEMS[system]
    for name, why, places, at in found:
        what = {"": f"{title} has no `{name}`", "private": f"`{name}` is private on {title}", "file": f"{title} has no file {name}"}.get(why, f"`{name}` {why} on {title}")
        print(f"names.py: {what}, and it won't build there. Asked for by", file=sys.stderr)
        for path, line in places[:5]:
            print(f"    {path}:{line}", file=sys.stderr)
        if len(places) > 5:
            print(f"    and {len(places) - 5} more", file=sys.stderr)
        if at:
            print(f"  The Mac has it at {at[0]}:{at[1]}.", file=sys.stderr)
    if found and system == "windows":
        print(f"  Either say in the file of {folder} that stands for that module what it is there (or in {folder}/lib.rt, which has the small ones),\n"
              f"  or, if the Mac's file knows no system, add it to the list in {script}, to {folder}/lib.rt and to .gitignore.", file=sys.stderr)
    elif found:
        print(f"  Either say in the file of {folder} that stands for that module what it is there (or in {folder}/small.rt),\n"
              f"  or, if the Mac's file knows no system, name it in {folder}/lib.rt.", file=sys.stderr)


def sources(rev=None):
    keep = lambda path: path.endswith((".rt", ".rs", ".js", ".css", ".webmanifest", ".html", ".sh")) and path.startswith(("src/", "examples/win/", "tools/win/", "tools/linux/"))
    if rev:
        data = subprocess.run(["git", "-C", HERE, "archive", rev, "src", "examples", "tools"], check=True, stdout=subprocess.PIPE).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as all:
            return {it.name: all.extractfile(it).read().decode() for it in all if it.isfile() and keep(it.name)}
    # Without what git ignores: on a machine that has built for Windows, copies from another day are among them.
    named = subprocess.run(["git", "-C", HERE, "ls-files", "-co", "--exclude-standard", "src", "examples/win", "tools/win", "tools/linux"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if named.returncode == 0:
        paths = named.stdout.decode().splitlines()
    else:
        paths = [os.path.relpath(os.path.join(at, name), HERE) for top in ("src", "examples/win", "tools/win", "tools/linux") for at, _, names in os.walk(os.path.join(HERE, top)) for name in names]
    out = {}
    for path in paths:
        if keep(path) and os.path.exists(os.path.join(HERE, path)):
            with open(os.path.join(HERE, path), encoding="utf-8") as file:
                out[path] = file.read()
    return out


def main(words):
    rev = None
    if "--at" in words:
        at = words.index("--at")
        rev = words[at + 1]
        del words[at:at + 2]
    count = "--count" in words
    chosen = [it for it in words if it != "--count"] or list(SYSTEMS)
    if any(it not in SYSTEMS for it in chosen):
        sys.exit(__doc__)
    files, failed = sources(rev), False
    own = mac(files)
    for system in chosen:
        found, tree = look(files, system, own)
        say(system, found)
        failed |= bool(found)
        if count:
            print(f"{system}: {len(tree.modules)} modules, {tree.lines} lines, {sum(len(it.refs) for it in tree.modules.values())} paths, {len(found)} missing")
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv[1:])
