#!/usr/bin/env python3
"""shrink.py objects FOLDER CRATE OBJECT...   before `rattle link`: writes an object for each of these into FOLDER, which
                                          together are the same program with less code. CRATE is the one with main
shrink.py linked FOLDER LINKED             after it: packs the constants in what it wrote, and names the functions again
shrink.py knows OBJECT                     ends with 0 if this compiler's objects can be read here

For the optimized build (tools/build.sh). `rattle link` keeps an item with all that belongs to it, keeps each copy of the same
code, and starts each piece at a multiple of 16. Between the crates' objects and the link every reference still has its
relocation, so here it is known what refers to what:
  1. What main doesn't lead to goes, symbol by symbol. The link decides the same item by item.
  2. Functions with the same code become one, also if they only differ in which of two such functions they call. So do
     constants that have no name in the source, and what the link makes for calls of the same function in C. A type's table
     is found by the address of its recipe, a pointer to a function by that of its descriptor, and a static has an address
     of its own: none of those are ever joined.
  3. The code is laid out here in units, one directly after the other, so that only what is referred to by an address, and not
     by a distance, starts at a multiple of 16. The link has to keep them so, and `linked` checks that it did.
  4. In what the link wrote, each reference to a constant has a relocation. So the constants can be moved: strings that are
     a part of another aren't written again, and the rest take no more room than their alignment asks for.

The format is what compiler/backend/object of the compiler writes, and nothing says that the next one keeps it. So this reads
the objects of the compilers in KNOWN only, and says so of any other. docs/WHY.md 135 says why each step is sound."""
import json
import os
import struct
import sys

# The hash of the compiler's sources, which each of its files starts with.
KNOWN = {b"071f6618320a4390": "rattle-native-aarch64-macos-2026-12-22b"}

FUNCTION, STATIC, LOCAL, RUNTIME, MARKER, RECIPE, THUNK, DESCRIPTORS, SHORTCUT = range(9)
CODE, CONSTANT, VARIABLE, ZEROED, THREAD_LOCAL, CACHE = range(6)
WORD_LOW, WORD_HIGH, BRANCH, ADDRESS = 3, 4, 8, 10  # of the fields, those that the compiler uses for this Mac
IMPORT, ENTRY, ENDS_THREAD = 0, 3, 4  # the roles of a function at the border to C, of those that matter here
M = (1 << 64) - 1
SLOT = 16  # what the link rounds each piece of code up to
RECIPE_ALIGN = 8


class Refused(Exception):
    pass


def check(holds, why):
    if not holds:
        raise Refused(why)


# --- what the compiler writes

def checksum(data):
    """compiler/encoding/src/checksum.rt"""
    word, state = 0xD6B14C937E25A8F7, 0x8F3AD52C69E41B7D
    padded = bytes(data) + bytes(32 - len(data) % 32)
    words = struct.unpack("<%dQ" % (len(padded) // 8), padded)
    total = len(data)
    lanes = []
    for lane in range(4):
        s = state
        for w in words[lane::4]:
            s ^= w * word & M
            s = ((s << 29 | s >> 35) & M) * state & M
        lanes.append(s)
    for w in lanes:
        total ^= w * word & M
        total = ((total << 29 | total >> 35) & M) * state & M
    return struct.pack("<Q", total)


def child(parent, name):
    """The id of an item in another: compiler/base/src/item.rt"""
    for byte in name + b"\xff":
        parent = (parent ^ byte) * 0x100000001B3 & M
    return parent


def root(name):
    return child(0xCBF29CE484222325, name)


class Reader:
    def __init__(self, data, at=0, end=None):
        self.data, self.at, self.end = data, at, len(data) if end is None else end

    def take(self, count):
        start = self.at
        self.at += count
        check(self.at <= self.end, "an object ends too early")
        return self.data[start:self.at]

    def u8(self):
        return self.take(1)[0]

    def u32(self):
        return int.from_bytes(self.take(4), "little")

    def u64(self):
        return int.from_bytes(self.take(8), "little")

    def count(self):
        first = self.u8()
        return self.u32() if first == 255 else first

    def symbol(self):
        kind = self.u8()
        if kind == RUNTIME:
            which = self.u8()
            check(which <= 16, "an unknown runtime routine")
            return kind, which, self.u64() if which == 9 else self.u8() if which == 10 else 0
        if kind == MARKER:
            return kind, self.u8()
        check(kind <= SHORTCUT, "an unknown kind of symbol")
        return kind, self.u64()

    def declaration(self):
        symbol = self.symbol()
        name = self.take(self.count())
        return symbol, name, self.take(self.u32())

    def definition(self):
        symbol, name, interface = self.declaration()
        kind = self.u8()
        if kind == CODE:
            code, references = self.take(self.u32()), []
            for _ in range(self.count()):
                offset, field = self.u32(), self.u8()
                check(field in (WORD_LOW, WORD_HIGH, BRANCH, ADDRESS), "an unknown kind of reference")
                references.append((offset, field, self.symbol()))
            return Item(symbol, name, interface, kind, code, references, 1)
        if kind in (CONSTANT, VARIABLE):
            runs = []
            for _ in range(self.count()):
                runs.append(self.take(self.u64()))
                runs.append(bytes(self.u64()))
            pointers = []
            for _ in range(self.count()):
                offset, target, addend = self.u64(), self.symbol(), self.u64()
                pointers.append((offset, addend, target))
            return Item(symbol, name, interface, kind, b"".join(runs), pointers, self.u64())
        check(kind <= CACHE, "an unknown kind of contents")
        return Item(symbol, name, interface, kind, self.u64(), [], self.u64())


class Item:
    """A definition. The contents of what starts as zeros are their number."""
    __slots__ = "symbol", "name", "interface", "kind", "contents", "references", "align"

    def __init__(self, *all):
        self.symbol, self.name, self.interface, self.kind, self.contents, self.references, self.align = all

    def targets(self):
        return [it[2] for it in self.references]


def read(path):
    """The file's header, versions and limits as they are, its definitions, and its imports."""
    with open(path, "rb") as file:
        data = file.read()
    line = data[:data.find(b"\n") + 1]
    words = line.split()
    check(len(words) == 3 and words[0] == b"rattle" and words[2] == b"object", f"{path} is no object")
    check(words[1] in KNOWN, f"another compiler wrote {path} ({words[1].decode(errors='replace')}), "
          "and whether its objects are the same hasn't been looked at")
    versions = len(line) + 8 + struct.unpack_from("<Q", data, len(line))[0]
    # From the end: two lengths of the listing, the listing, the index's length, the index, the blocks.
    front = len(data) - 24 - struct.unpack_from("<I", data, len(data) - 12)[0]
    index = front - 12 - struct.unpack_from("<I", data, front - 12)[0]
    reader = Reader(data, index, front - 20)
    imports = [reader.declaration() for _ in range(reader.count())]
    lengths = reader.take(reader.u32())
    lengths = struct.unpack("<%dQ" % (len(lengths) // 8), lengths)
    sums = reader.take(reader.u32())
    check(reader.at == reader.end, f"{path} has an index of another form")
    at = index - sum(lengths)
    check(at - versions == 12, f"{path} has limits of another form")
    limits, items = data[versions:at], []
    for number, length in enumerate(lengths):
        end = at + length - 8
        check(data[end:end + 8] == sums[8 * number:8 * number + 8], f"{path} is damaged")
        reader = Reader(data, at, end)
        items.extend(reader.definition() for _ in range(reader.count()))
        check(reader.at == end, f"{path} has a block of another form")
        at += length
    return data[:versions] + limits, items, imports


def count(number):
    return bytes([number]) if number < 255 else struct.pack("<BI", 255, number)


def symbol_bytes(symbol):
    kind = symbol[0]
    if kind == RUNTIME:
        which = symbol[1]
        rest = struct.pack("<Q", symbol[2]) if which == 9 else bytes([symbol[2]]) if which == 10 else b""
        return bytes([kind, which]) + rest
    if kind == MARKER:
        return bytes(symbol)
    return struct.pack("<BQ", *symbol)


def declaration_bytes(symbol, name, interface):
    return b"".join((symbol_bytes(symbol), count(len(name)), name, struct.pack("<I", len(interface)), interface))


def definition_bytes(it):
    out = [declaration_bytes(it.symbol, it.name, it.interface), bytes([it.kind])]
    if it.kind == CODE:
        out += [struct.pack("<I", len(it.contents)), it.contents, count(len(it.references))]
        out += [struct.pack("<IB", offset, field) + symbol_bytes(target) for offset, field, target in it.references]
    elif it.kind in (CONSTANT, VARIABLE):
        # One run, and no zeros after it: the link writes the same either way.
        out += [count(1), struct.pack("<Q", len(it.contents)), it.contents, bytes(8), count(len(it.references))]
        out += [struct.pack("<Q", offset) + symbol_bytes(target) + struct.pack("<Q", addend)
                for offset, addend, target in it.references]
        out.append(struct.pack("<Q", it.align))
    else:
        out.append(struct.pack("<QQ", it.contents, it.align))
    return b"".join(out)


def summed(data):
    return data + checksum(data)


def words_bytes(words):
    return struct.pack("<I%dQ" % len(words), 8 * len(words), *words)


def write(path, head, crossings, items, imports):
    """The crossings have a block of their own, as the link reads those first. It reads the rest whole, so the listing
    of the other blocks can be empty."""
    blocks = [summed(count(len(some)) + b"".join(map(definition_bytes, some))) for some in (crossings, items) if some]
    index = count(len(imports)) + b"".join(declaration_bytes(*it) for it in imports)
    index += words_bytes([len(it) for it in blocks]) + struct.pack("<I", 8 * len(blocks)) + b"".join(it[-8:] for it in blocks)
    index = summed(index)
    front = b"".join(blocks) + index + summed(struct.pack("<I", len(index)))
    listing = words_bytes([]) + words_bytes([0]) + words_bytes([]) * 3 + count(0)
    if crossings:
        listing += count(1) + struct.pack("<QQ", 0, len(blocks[0])) + blocks[0][-8:]
    else:
        listing += count(0)
    listing = summed(listing + count(0) + count(0) + struct.pack("<QI", len(front), 0))
    length = summed(struct.pack("<I", len(listing)))
    with open(path, "wb") as file:
        file.write(b"".join((head, front, listing, length, length)))


# --- 1. what main leads to

def is_crossing(it):
    """What a crate says of a function at the border to C, for the link: compiler/backend/abi/ffi/foreign/src/crossing.rt"""
    return (it.symbol[0] == STATIC and it.kind == CONSTANT and len(it.contents) >= 8
            and child(int.from_bytes(it.contents[:8], "little"), b"extern-crossing") == it.symbol[1])


class Crossing:
    """Its function, that function's path, its role, and what the link makes of these: the C name, if there is one, and the
    signature."""

    def __init__(self, it):
        reader = Reader(it.contents)
        self.function = reader.u64()
        self.path = reader.take(reader.count())
        self.role = reader.u8()
        check(self.role <= ENDS_THREAD, "an unknown role at the border to C")
        self.rest = it.contents[reader.at:-8]  # the end is a checksum of all of it
        self.has_name = reader.u8()

    def adapter(self):
        """The code that the link makes to go over the border."""
        return FUNCTION, child(root(b"extern"), self.path + b"::adapter")


def is_copy(it):
    """Whether it says that a function has a copy for certain types. Nothing refers to one, and the start code runs it."""
    return (it.symbol[0] == STATIC and it.references and it.kind == CONSTANT
            and it.references[0][2] == (RECIPE, it.symbol[1]))


def reach(items, roots):
    """What stays."""
    live, pending = set(), list(roots)

    def spread():
        while pending:
            symbol = pending.pop()
            if symbol in live or symbol not in items:
                continue
            live.add(symbol)
            it = items[symbol]
            pending.extend(it.targets())
            kind, number = symbol[0], symbol[1]
            if kind == THUNK and it.contents == b"":
                pending.append((FUNCTION, number))  # it has the address of what follows
            elif kind == STATIC:
                pending.append((RECIPE, number))  # for the start code, which fills in a static's tables
            elif kind == RECIPE:
                pending.append((SHORTCUT, number))  # where the runtime puts what the recipe makes

    # As in compiler/backend/link/prune/src/copies.rt: a copy is of use if all else that it names stays.
    waiting = []
    for it in items.values():
        if is_copy(it):
            own = it.symbol[1]
            named = {t[1] for t in items[(RECIPE, own)].targets() if t[0] not in (RUNTIME, MARKER)}
            copies = {n for n in named if child(n, b"declares it") == own}
            check(copies, "the declaration of a copy names none")
            waiting.append((it.symbol, named - copies - {own}))
    spread()
    while True:
        stay = {number for kind, number in live}
        ready = [it for it in waiting if it[1] <= stay]
        if not ready:
            return live
        waiting = [it for it in waiting if not it[1] <= stay]
        pending.extend(symbol for symbol, _ in ready)
        spread()


# --- 2. what is the same

def has_no_name(it):
    """Whether it is a constant that the compiler made of an expression. Nothing says that two of those differ in address."""
    last = it.name.rsplit(b"::", 1)[-1]
    return last == b"constant-value" or last.rstrip(b"0123456789") in (b"string-", b"promoted-", b"file-path-")


def fold(items, order, apart):
    """Gives each symbol the first that is the same. Two are the same unless something tells them apart: first what they
    hold, and then, until nothing changes, what their references lead to. So two that only call each other are, too."""
    same = {}
    for symbol in order:
        it = items[symbol]
        if symbol not in apart and (
                (it.kind == CODE and symbol[0] in (FUNCTION, THUNK) and it.contents)
                or (it.kind == CONSTANT and has_no_name(it) and all(t[0] != SHORTCUT for t in it.targets()))):
            same[symbol] = None
    groups = {}
    for symbol in same:
        it = items[symbol]
        key = it.kind, it.contents, tuple((a, b, None if t in same else t) for a, b, t in it.references)
        groups.setdefault(key, []).append(symbol)
    groups = list(groups.values())
    for group in groups:
        for symbol in group:
            same[symbol] = group[0]
    inner = {s: [t for t in items[s].targets() if t in same] for g in groups if len(g) > 1 for s in g}
    splitting = True
    while splitting:
        splitting, after = False, []
        for group in groups:
            if len(group) == 1:
                continue
            parts = {}
            for symbol in group:
                parts.setdefault(tuple([same[t] for t in inner[symbol]]), []).append(symbol)
            after.extend(parts.values())
            if len(parts) > 1:
                splitting = True
                # Not before all of this group have been looked at. That others already see it only saves a round.
                for part in parts.values():
                    for symbol in part:
                        same[symbol] = part[0]
        groups = after
    for group in groups:
        items[group[0]].align = max(items[symbol].align for symbol in group)
    return same


# --- 3. where the code is

class Unit:
    """Code that the link gets as one piece. The first in it has a symbol, and the rest are known by their places."""

    def __init__(self, start):
        self.start, self.end, self.those = start, start, []


def layout(items, order, first, starts):
    """Gives the units, and where each piece of code is. `first` begins the first one."""
    units, places, at = [], {}, 0
    # The recipes are data that is seldom read, so they don't lie between the functions.
    order = [first] + [s for s in order if s[0] != RECIPE and s != first] + [s for s in order if s[0] == RECIPE]
    for symbol in order:
        align = SLOT if symbol in starts else RECIPE_ALIGN if symbol[0] == RECIPE else 4
        at = (at + align - 1) // align * align
        if symbol in starts:
            units.append(Unit(at))
        places[symbol] = at
        units[-1].those.append(symbol)
        at += len(items[symbol].contents)
        if symbol == first:
            at += 4  # the word that `shrink` fills in
        units[-1].end = (at + SLOT - 1) // SLOT * SLOT
    return units, places


def resolve(code, at, field, distance):
    """As compiler/backend/link/src/macho/relocations.rt does for a target in the same section."""
    if field == BRANCH:
        check(distance % 4 == 0 and -(1 << 27) <= distance < 1 << 27, "a branch doesn't reach")
        word = struct.unpack_from("<I", code, at)[0]
        check(word & 0x7C000000 == 0x14000000, "a branch is none")
        struct.pack_into("<I", code, at, word & 0xFC000000 | distance // 4 & 0x3FFFFFF)
    elif field == WORD_LOW:
        struct.pack_into("<I", code, at, distance & 0xFFFFFFFF)
    else:
        # It counts from the low half, which is just before.
        struct.pack_into("<I", code, at, (distance + 4) >> 32 & 0xFFFFFFFF)


def shrink(objects, crate):
    """Gives the crossings, the other definitions, the imports, and what `linked` needs to know."""
    items, imports = {}, {}
    for _, own, _ in objects:
        for it in own:
            check(it.symbol not in items, f"{it.name.decode()} is defined twice")
            items[it.symbol] = it
    for _, _, declared in objects:
        for symbol, name, interface in declared:
            if symbol in items:
                # The link would say this, but from here on it doesn't see the import.
                other = items[symbol]
                check((other.name, other.interface) == (name, interface), f"{name.decode()} isn't what another crate expects")
            else:
                imports[symbol] = symbol, name, interface
    main = FUNCTION, child(root(crate.encode()), b"main")
    check(main in items, f"{crate} has no main")

    crossings = [it for it in items.values() if is_crossing(it)]
    check(crossings, "the program calls nothing in C")  # the link would then read the listing, which is left out here
    roots, outside, at_border, adapters, made = [main], {main}, set(), {}, {}
    for it in map(Crossing, crossings):
        function = FUNCTION, it.function
        # The link makes the code by which C enters such a function, and that calls it by its symbol.
        if it.role in (ENTRY, ENDS_THREAD):
            outside.add(function)
            if it.role == ENDS_THREAD or it.has_name:
                roots.append(function)
        if it.role in (IMPORT, ENTRY):
            at_border.add((DESCRIPTORS, it.function))
        # What it makes for a call into C depends on the C name and the signature, so one is enough for all that are alike.
        # Most files declare the shapes of objc_msgSend that they use.
        if it.role == IMPORT:
            adapters[it.adapter()] = made.setdefault(it.rest, it.adapter())
    check(not any(it in items for it in adapters), "an adapter is there before the link")
    for it in items.values():
        if it.kind == CODE:
            it.references = [(a, b, adapters.get(t, t)) for a, b, t in it.references]
    live = reach(items, roots)
    outside &= live
    border = {it.symbol for it in crossings}
    order = [s for s in items if s in live and s not in border and not (s[0] == THUNK and items[s].contents == b"")]

    stays = {s: s for s in order}
    stays.update(fold(items, order, outside))
    for symbol in live:
        if symbol[0] == THUNK and items[symbol].contents == b"":
            stays[symbol] = stays[(FUNCTION, symbol[1])]
    alike = {}
    for symbol in order:
        if stays[symbol] != symbol:
            alike.setdefault(stays[symbol], []).append(symbol)
    order = [s for s in order if stays[s] == s]
    code = [s for s in order if items[s].kind == CODE]

    # The start code refers to the recipes of copies, and to those of statics that hold tables.
    starts = outside | {s for s in code if s[0] == RECIPE and (STATIC, s[1]) in live}
    kept = set(starts)
    for symbol in order:
        for _, field, target in items[symbol].references:
            target = stays.get(target, target)
            if target in items and items[target].kind == CODE and (items[symbol].kind != CODE or field == ADDRESS):
                starts.add(target)
    units, places = layout(items, code, main, starts)

    # A unit goes by a new symbol, as the link leaves out a function's recipe and thunk where it sees no use of them. What
    # the link or the start code refers to keeps its own.
    names, taken = {}, {s[1] for s in items}

    def fresh(what):
        number = child(root(b"shrink"), what)
        check(number not in taken, "two items have one hash")
        taken.add(number)
        return FUNCTION, number

    for number, unit in enumerate(units):
        names[unit.those[0]] = unit.those[0] if unit.those[0] in kept else fresh(b"%d" % number)
    holder = fresh(b"holder")

    def rename(target):
        target = stays.get(target, target)
        return names.get(target, target)

    rest = []
    for number, unit in enumerate(units):
        whole, references = bytearray(unit.end - unit.start), []
        for symbol in unit.those:
            it, at = items[symbol], places[symbol] - unit.start
            whole[at:at + len(it.contents)] = it.contents
            for offset, field, target in it.references:
                offset += at
                target = stays.get(target, target)
                if field != ADDRESS and target in places:
                    resolve(whole, offset, field, places[target] - (unit.start + offset))
                else:
                    references.append((offset, field, names.get(target, target)))
        lead = items[unit.those[0]]
        name = lead.name if number == 0 else b"unit#%d" % number  # the start code expects main's name
        rest.append(Item(names[lead.symbol], name, lead.interface if lead.symbol in kept else b"", CODE, whole, references, 1))
    held = Item(holder, b"holder#", b"", CODE, b"", [], 1)
    rest[0].references.append((len(items[main].contents), WORD_LOW, holder))
    rest.append(held)

    constants = []
    for symbol in order:
        it = items[symbol]
        if it.kind == CODE:
            continue
        name = it.name
        if it.kind == CONSTANT and not it.references:
            name = b"constant#%d" % len(constants)
            constants.append((it.align, len(it.contents), it.name.decode()))
        rest.append(Item(symbol, name, it.interface, it.kind, it.contents,
                         [(a, b, rename(t)) for a, b, t in it.references], it.align))
    lost = unseen(rest, [names[unit.those[0]] for unit in units], at_border)
    held.contents = bytes(4 * len(lost))
    held.references = [(4 * number, WORD_LOW, symbol) for number, symbol in enumerate(lost)]

    # The adapters are made after how the types in a function's signature are laid out, and the link reads that from what
    # is declared with their recipes. Nothing refers to these empty ones, so none of them stays.
    kinds = {}
    for kind, number in items:
        kinds.setdefault(number, set()).add(kind)
    has = {it.symbol for it in rest}
    for number, those in kinds.items():
        if those == {RECIPE} and (RECIPE, number) not in has:
            it = items[(RECIPE, number)]
            rest.append(Item(it.symbol, it.name, it.interface, CODE, b"", [], 1))

    def called(symbol):
        return (items[symbol].name + (b".thunk" if symbol[0] == THUNK else b"")).decode()

    known = [(unit.start, unit.end, [(places[s], [called(s)] + [called(o) for o in alike.get(s, ())]) for s in unit.those])
             for unit in units]
    return crossings, rest, list(imports.values()), {"main": rest[0].name.decode(), "units": known, "constants": constants}


def unseen(rest, units, at_border):
    """The link follows references from main, and leaves out what it doesn't come to. The calls between units are filled in by
    now, so it can't see those. This finds the units that it needs to be told of."""
    # The link turns a reference to such a constant into one to the code that C enters by.
    turned = {it.symbol for it in rest if it.kind in (CONSTANT, VARIABLE) and len(it.references) == 1
              and it.references[0][2] in at_border}
    of = {}
    for it in rest:
        of.setdefault(it.symbol[1], []).extend(t[1] for t in it.targets() if t[0] not in (RUNTIME, MARKER) and t not in turned)
    seen, pending, lost = set(), [], []
    for symbol in units:
        if symbol[1] not in seen and symbol != units[0]:
            lost.append(symbol)
        pending.append(symbol[1])
        while pending:
            number = pending.pop()
            if number not in seen:
                seen.add(number)
                pending.extend(of.get(number, ()))
    return lost


def objects(folder, crate, paths):
    all = [read(path) for path in paths]
    crossings, items, imports, known = shrink(all, crate)
    os.makedirs(folder, exist_ok=True)
    for number, (head, _, _) in enumerate(all):
        # The link checks that the crates were made for each other, by what each file starts with. So each one stays.
        last = number == len(all) - 1
        write(f"{folder}/{number:02}.rto", head, *((crossings, items, imports) if last else ([], [], [])))
    with open(f"{folder}/known.json", "w") as file:
        json.dump(known, file)


# --- 4. what the link wrote

def pack(section, constants, others):
    """Puts the constants anew. `constants` has a place, a size and an alignment for each number, and `others` the places and
    sizes of what isn't ours, which stays as aligned as the link had it. Gives the bytes, and the new place of each."""
    out, new, texts = bytearray(), {}, []

    def put(data, align):
        out.extend(bytes(-len(out) % align))
        at = len(out)
        out.extend(data)
        return at

    for key, (at, size, align) in sorted([*others.items(), *constants.items()], key=lambda it: (-it[1][2], it[1][0])):
        data = section[at:at + size]
        if align > 1:
            new[key] = put(data, align)
        else:
            texts.append((key, data))
    seen, longest = bytearray(out), set()
    for data in sorted({data for _, data in texts}, key=lambda it: (-len(it), it)):  # the same each time
        if data not in seen:
            seen += data
            longest.add(data)
    for key, data in texts:
        if data in longest:
            longest.remove(data)
            new[key] = put(data, 1)
    for key, data in texts:
        if key not in new:
            at = out.find(data)
            new[key] = at if at >= 0 else put(data, 1)  # it was across two that lie elsewhere now
    for key, (at, size, align) in [*others.items(), *constants.items()]:
        check(out[new[key]:new[key] + size] == section[at:at + size] and new[key] % align == 0, "a constant got lost")
    return out, new


def linked(folder, path):
    with open(f"{folder}/known.json") as file:
        known = json.load(file)
    with open(path, "rb") as file:
        data = bytearray(file.read())
    magic, _, _, kind, commands = struct.unpack_from("<5I", data)
    check(magic == 0xFEEDFACF and kind == 1, "the link wrote no object")
    sections, table, dynamic, at = [], None, None, 32
    for _ in range(commands):
        command, size = struct.unpack_from("<II", data, at)
        if command == 0x19:
            for number in range(struct.unpack_from("<I", data, at + 64)[0]):
                place = at + 72 + 80 * number
                sections.append((bytes(data[place:place + 16]).rstrip(b"\0"), place) + struct.unpack_from("<QQIIII", data, place + 32))
        elif command == 2:
            table = at
        elif command == 11:
            dynamic = at
        at += size
    check([it[0] for it in sections[:2]] == [b"__text", b"__const"] and table and dynamic, "the link wrote other sections")
    _, count_, names_at, names_size = struct.unpack_from("<4I", data, table + 8)
    symbols_at = struct.unpack_from("<I", data, table + 8)[0]
    locals_ = struct.unpack_from("<6I", data, dynamic + 8)[1]
    names = bytes(data[names_at:names_at + names_size])
    symbols = []
    for number in range(count_):
        at_name, kind, section, description, value = struct.unpack_from("<IBBHQ", data, symbols_at + 16 * number)
        symbols.append([names[at_name:names.index(b"\0", at_name)], kind, section, description, value])

    # The units have to be where they were laid out.
    text = sections[0][2]
    found = {}
    for number, (name, _, section, _, value) in enumerate(symbols[:locals_]):
        if section == 1 and (name.startswith(b"unit#") or name == known["main"].encode()):
            check(name not in found, "a unit is there twice")
            found[name] = number, value - text
    base, more = found[known["main"].encode()][1], []
    check(len(found) == len(known["units"]), "the link left out some units")
    for number, (start, end, those) in enumerate(known["units"]):
        name = b"unit#%d" % number if number else known["main"].encode()
        entry, value = found[name]
        check(value - base == start, "the link put a unit elsewhere")
        symbols[entry][0] = those[0][1][0].encode()
        for at, called in those:
            more += [[it.encode(), 0xE, 1, 0, text + base + at] for it in (called if at != start else called[1:])]

    # The constants. Whatever refers to one does so by its symbol.
    _, header, address, size, offset, _, _, relocated = sections[1]
    check(relocated == 0, "a constant refers to something")
    ours, others, those = {}, {}, sorted((it[4], n) for n, it in enumerate(symbols) if it[2] == 2)
    for (value, number), after in zip(those, [it[0] for it in those[1:]] + [address + size]):
        name = symbols[number][0]
        if name.startswith(b"constant#"):
            align, length, called = known["constants"][int(name[9:])]
            check(value % align == 0 and value + length <= after, "a constant is elsewhere")
            ours[number] = value - address, length, align
            symbols[number][0] = called.encode()
        else:
            others[number] = value - address, after - value, SLOT
    packed, new = pack(bytes(data[offset:offset + size]), ours, others)
    check(len(packed) <= size, "the constants have become larger")
    for number, at in new.items():
        symbols[number][4] = address + at
    data[offset:offset + size] = packed + bytes(size - len(packed))
    struct.pack_into("<Q", data, header + 40, len(packed))

    # The new names go behind the other local ones, and what comes after those has other numbers.
    for _, _, _, _, _, _, relocations, number in sections:
        entries = list(struct.unpack_from("<%dI" % (2 * number), data, relocations))
        for index in range(1, 2 * number, 2):
            word = entries[index]
            if word >> 28 == 10:
                continue  # an addend
            check(word >> 27 & 1, "a reference has no symbol")
            if word & 0xFFFFFF >= locals_:
                entries[index] = word + len(more)
        struct.pack_into("<%dI" % (2 * number), data, relocations, *entries)
    symbols[locals_:locals_] = more
    check(len(symbols) < 1 << 24, "there are too many names")
    texts, entries, at = [b"\0"], [], 1
    for name, kind, section, description, value in symbols:
        entries.append(struct.pack("<IBBHQ", at, kind, section, description, value))
        texts.append(name + b"\0")
        at += len(name) + 1
    data.extend(bytes(-len(data) % 8))
    start = len(data)
    data.extend(b"".join(entries))
    struct.pack_into("<4I", data, table + 8, start, len(symbols), len(data), at)
    data.extend(b"".join(texts))
    first, own, defined, exported, undefined, missing = struct.unpack_from("<6I", data, dynamic + 8)
    struct.pack_into("<6I", data, dynamic + 8, first, own + len(more), defined + len(more), exported, undefined + len(more), missing)
    with open(path + ".partial", "wb") as file:
        file.write(data)
    os.replace(path + ".partial", path)


def main(arguments):
    try:
        if arguments[:1] == ["objects"] and len(arguments) > 3:
            objects(arguments[1], arguments[2], arguments[3:])
        elif arguments[:1] == ["linked"] and len(arguments) == 3:
            linked(*arguments[1:])
        elif arguments[:1] == ["knows"] and len(arguments) == 2:
            read(arguments[1])
        else:
            sys.exit(__doc__)
    except Refused as why:
        sys.exit(f"shrink.py: {why}")
    except (struct.error, IndexError, KeyError, ValueError) as why:
        sys.exit(f"shrink.py: the format isn't the known one ({type(why).__name__}: {why})")


if __name__ == "__main__":
    main(sys.argv[1:])
