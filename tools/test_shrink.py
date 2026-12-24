#!/usr/bin/env python3
"""test_shrink.py                  tests of shrink.py on made-up objects
test_shrink.py FOLDER           after an OPT=1 build into FOLDER, such as out/build-opt: whether FOLDER/linked.o is the program
                                that the crates' objects are, item by item

The second one doesn't trust shrink.py with more than reading the objects. It starts at main, in the objects and in what
the link wrote, and follows both: the instructions are the same, and each reference leads to the place of what it led to
before. An item has one place, and two items that something can tell apart by their addresses have two."""
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shrink as s  # noqa: E402

RET, NOP = struct.pack("<I", 0xD65F03C0), struct.pack("<I", 0xD503201F)
CALL, JUMP = struct.pack("<I", 0x94000000), struct.pack("<I", 0x14000000)
TAKE = struct.pack("<II", 0x90000000, 0x91000000)  # adrp and add


# --- made-up objects

def function(name, code, references=(), kind=s.FUNCTION, called=None):
    return s.Item((kind, name), called or b"f%d" % name, b"i", s.CODE, code, list(references), 1)


def constant(name, data, references=(), called=b"a::string-1", align=1):
    return s.Item((s.STATIC, name), called, b"", s.CONSTANT, data, list(references), align)


def recipe(name, data=b"recipe", references=()):
    return s.Item((s.RECIPE, name), b"r%d" % name, b"", s.CODE, data + bytes(8 * len(references)),
                  [(len(data) + 8 * n + 4 * half, s.WORD_LOW + half, t) for n, t in enumerate(references) for half in (0, 1)], 1)


def border(of, path, role, name=None, signature=b"signature"):
    data = struct.pack("<Q", of) + s.count(len(path)) + path + bytes([role])
    data += b"\0" if name is None else b"\1" + s.count(len(name)) + name
    return s.Item((s.STATIC, s.child(of, b"extern-crossing")), path + b"::extern-crossing", b"", s.CONSTANT,
                  data + signature + bytes(8), [], 1)


def f(number):
    return s.FUNCTION, number


MAIN = s.child(s.root(b"top"), b"main")


def program(*items, calls=(), takes=()):
    code = CALL * len(calls) + TAKE * len(takes) + RET
    references = [(4 * n, s.BRANCH, t) for n, t in enumerate(calls)]
    references += [(4 * len(calls) + 8 * n, s.ADDRESS, t) for n, t in enumerate(takes)]
    everything = [function(MAIN, code, references, called=b"top::main"), border(9000, b"c::puts", 0, b"puts"), *items]
    return s.shrink([(b"", everything, [])], "top")


def names(known):
    """Each group of functions that became one."""
    return [set(called) for _, _, those in known["units"] for _, called in those]


def unused_goes():
    _, rest, _, known = program(function(1, RET), function(2, NOP + RET, [(0, s.BRANCH, f(3))]), function(3, RET + RET), calls=[f(1)])
    assert names(known) == [{"top::main"}, {"f1"}], names(known)


def same_becomes_one():
    # 1 and 2 call each other, and so do 3 and 4. 5 differs in what 6 is, two calls away.
    pairs = [function(a, CALL + RET, [(0, s.BRANCH, f(b))]) for a, b in ((1, 2), (2, 1), (3, 4), (4, 3), (5, 6))]
    _, _, _, known = program(*pairs, function(6, CALL + RET, [(0, s.BRANCH, f(7))]), function(7, NOP + RET), calls=[f(n) for n in range(1, 6)])
    assert names(known) == [{"top::main"}, {"f1", "f2", "f3", "f4"}, {"f5"}, {"f6"}, {"f7"}], names(known)


def identity_stays():
    # Types and descriptors go by their address, and statics have one of their own.
    descriptors = [s.Item((s.DESCRIPTORS, n), b"d", b"", s.CONSTANT, bytes(32), [(0, 0, f(n))], 8) for n in (1, 2)]
    named = [constant(n, b"same", called=b"a::NAMED") for n in (20, 21)]
    entries = [border(n, b"e%d" % n, 3) for n in (3, 4)]
    _, rest, _, known = program(
        recipe(10), recipe(11), *descriptors, *named, *entries, constant(30, b"same"), constant(31, b"same"),
        *(function(n, RET) for n in range(1, 6)), calls=[f(3), f(4), f(5)],
        takes=[(s.RECIPE, 10), (s.RECIPE, 11), *(it.symbol for it in descriptors + named), (s.STATIC, 30), (s.STATIC, 31)])
    kinds = [it.symbol for it in rest]
    assert all(it.symbol in kinds for it in descriptors + named)
    assert (s.STATIC, 30) in kinds and (s.STATIC, 31) not in kinds
    assert {"r10"} in names(known) and {"r11"} in names(known), names(known)
    # C enters 3 and 4 by their addresses. 5 may be the same as 1 and 2.
    assert {"f3"} in names(known) and {"f4"} in names(known) and {"f1", "f2", "f5"} in names(known), names(known)
    assert {f(3), f(4)} <= set(kinds)


def calls_lead_there():
    far = function(3, NOP * 5 + RET)
    _, rest, _, known = program(function(1, NOP + CALL + RET, [(4, s.BRANCH, f(3))]), far, recipe(12, references=[(s.RECIPE, 13)]),
                                recipe(13), calls=[f(1)], takes=[(s.RECIPE, 12)])
    text, places = bytearray(), {}
    for (start, end, those), it in zip(known["units"], rest):
        assert len(text) == start and end % 16 == 0 and len(it.contents) == end - start
        text += it.contents
        places.update((called[0], at) for at, called in those)

    def leads(at):
        return at + 4 * (struct.unpack_from("<I", text, at)[0] & 0x3FFFFFF)

    assert leads(0) == places["f1"] and leads(places["f1"] + 4) == places["f3"], places
    at = places["r12"] + 6
    assert at + struct.unpack_from("<q", text, at)[0] == places["r13"]


def copies_wait():
    # The declaration of a copy (50) of 40 for the type 41 is of use only if both are there without it.
    copy = 50
    own = s.child(copy, b"declares it")
    parts = [constant(own, bytes(8), [(0, 0, (s.RECIPE, own))], called=b"_declare_copy", align=8),
             recipe(own, references=[(s.RECIPE, 40), (s.RECIPE, 41), f(copy)]), recipe(40), recipe(41), function(copy, NOP + NOP + RET)]
    _, rest, _, known = program(*parts, takes=[(s.RECIPE, 40)])
    assert {"f50"} not in names(known)
    _, rest, _, known = program(*parts, takes=[(s.RECIPE, 40), (s.RECIPE, 41)])
    assert {"f50"} in names(known) and {(s.RECIPE, own), (s.STATIC, own)} <= {it.symbol for it in rest}


def one_adapter():
    def adapter(path):
        return f(s.child(s.root(b"extern"), path + b"::adapter"))
    edges = [border(60 + n, b"m%d" % n, 0, b"objc_msgSend", signature) for n, signature in enumerate((b"one", b"one", b"two"))]
    _, rest, _, known = program(*edges, calls=[adapter(b"m0"), adapter(b"m1"), adapter(b"m2")])
    assert [t[2] for t in rest[0].references[:3]] == [adapter(b"m0"), adapter(b"m0"), adapter(b"m2")]


def constants_pack():
    section = b"abcdefgh" + b"cde\0\0\0\0\0" + bytes(range(16)) + b"xyz\0"
    ours = {1: (0, 8, 1), 2: (8, 3, 1), 3: (16, 8, 8), 5: (0, 0, 1)}
    out, new = s.pack(section, ours, {4: (32, 4, 16)})
    assert bytes(out[new[2]:new[2] + 3]) == b"cde" and new[1] < new[2] < new[1] + 8 and new[3] % 8 == 0 and new[4] % 16 == 0
    assert len(out) == 4 + 4 + 8 + 8, out


def another_compiler():
    path = "/tmp/test_shrink.%d" % os.getpid()
    try:
        with open(path, "wb") as file:
            file.write(b"rattle 0123456789abcdef object\nand the rest")
        try:
            s.read(path)
        except s.Refused as why:
            assert "another compiler" in str(why)
        else:
            raise AssertionError("it read an object that it can't know")
    finally:
        os.remove(path)


def written_as_read():
    path = "/tmp/test_shrink.%d" % os.getpid()
    limits = bytes(12)
    head = b"rattle " + next(iter(s.KNOWN)) + b" object\n" + struct.pack("<Q", 3) + b"ver" + limits
    items = [function(1, CALL + RET, [(0, s.BRANCH, (s.RUNTIME, 9, 77))]), constant(2, b"a" * 300, [(8, 5, (s.MARKER, 4))]),
             s.Item((s.SHORTCUT, 3), b"x" * 255, b"", s.CACHE, 24, [], 8)]
    try:
        s.write(path, head, [border(9, b"p", 0, b"q")], items, [((s.FUNCTION, 8), b"puts", b"")])
        found = s.read(path)
    finally:
        os.remove(path)
    assert found[0] == head and found[2] == [((s.FUNCTION, 8), b"puts", b"")]
    fields = s.Item.__slots__
    assert [[getattr(it, n) for n in fields] for it in found[1][1:]] == [[getattr(it, n) for n in fields] for it in items]


# --- a real one

class Object:
    """What the link wrote."""

    def __init__(self, path):
        with open(path, "rb") as file:
            data = self.data = file.read()
        at, self.sections, self.at = 32, [], {}
        for _ in range(struct.unpack_from("<I", data, 16)[0]):
            command, size = struct.unpack_from("<II", data, at)
            if command == 0x19:
                self.sections = [struct.unpack_from("<QQIIII", data, at + 72 + 80 * n + 32) for n in range(6)]
            if command == 2:
                symbols, count, names, _ = struct.unpack_from("<4I", data, at + 8)
            at += size
        self.values, self.names, self.named = [], {}, {}
        for number in range(count):
            name, kind, section, _, value = struct.unpack_from("<IBBHQ", data, symbols + 16 * number)
            name = data[names + name:data.index(b"\0", names + name)]
            self.values.append(value if section else name)
            if section and not kind & 1:
                self.names.setdefault(value, set()).add(name)
                self.named.setdefault(name, set()).add(value)
        for address, _, _, _, relocations, number in self.sections:
            for n in range(number):
                place, word = struct.unpack_from("<iI", data, relocations + 8 * n)
                if word >> 28 != 10:
                    self.at.setdefault(address + place, []).append((word >> 28, self.values[word & 0xFFFFFF]))

    def bytes(self, address, size):
        for start, length, offset, _, _, _ in self.sections[:3]:
            if start <= address and address + size <= start + length:
                return self.data[offset + address - start:offset + address - start + size]
        raise AssertionError(f"nothing is written at {address:#x}")


def compare(folder):
    here = os.path.dirname(os.path.dirname(os.path.abspath(folder)))
    paths = [p for it in "core os access global alloc heap std".split() for p in glob.glob(f"{here}/out/library-opt/{it}-*.rto")]
    paths += [f"{folder}/{it}.rto" for it in "yeoul tarae_ring tarae_vt tarae battle battle_main".split()]
    items = {it.symbol: it for path in paths for it in s.read(path)[1]}
    made = Object(f"{folder}/linked.o")
    crossings = [s.Crossing(it) for it in items.values() if s.is_crossing(it)]
    adapters = {it.adapter(): it for it in crossings}
    entries = {(s.DESCRIPTORS, it.function): it for it in crossings if it.role in (s.IMPORT, s.ENTRY)}
    places, pending = {}, []

    def meet(symbol, address):
        if symbol in items and symbol[0] == s.STATIC and len(items[symbol].references) == 1 and items[symbol].references[0][2] in entries:
            # A pointer to an `extern "C" fn` is to what the link makes for it.
            it = entries[items[symbol].references[0][2]]
            symbol = it.adapter() if it.role == s.ENTRY else ("C", it.rest)
        if symbol not in places:
            places[symbol] = address
            pending.append(symbol)
        assert places[symbol] == address, f"{symbol} is at {places[symbol]} and {address}"

    main = min(made.named[b"battle_main::main"])  # its recipe and its descriptor have the same name
    meet((s.FUNCTION, s.child(s.root(b"battle_main"), b"main")), main)
    size = 0

    def follow():
        nonlocal size
        while pending:
            symbol = pending.pop()
            address = places[symbol]
            if symbol in adapters:
                it = adapters[symbol]
                names = made.names[address]
                if it.role == s.IMPORT:
                    assert any(adapters[(s.FUNCTION, s.child(s.root(b"extern"), n))].rest == it.rest for n in names), names
                else:
                    assert names == {it.path + b"::adapter"}, names
                    if it.role not in (s.ENTRY, s.ENDS_THREAD):
                        continue  # it calls a pointer that it is given
                    # It calls the function, which has a symbol. The others that it calls are routines.
                    end = min(a for a in made.names if a > address)
                    calls = set()
                    for at in range(address, end, 4):
                        word = struct.unpack("<I", made.bytes(at, 4))[0]
                        if word >> 26 == 0x25:
                            calls.add(at + 4 * ((word & 0x3FFFFFF ^ 0x2000000) - 0x2000000))
                    own = calls & made.named[it.path]
                    assert len(own) == 1, f"{it.path} is entered at {own}"
                    meet((s.FUNCTION, it.function), own.pop())
                continue
            it = items.get(symbol)
            if it is None:
                # The start code has the program's arguments at 2001: compiler/base/src/item.rt
                assert symbol[0] in ("C", s.RUNTIME, s.MARKER) or symbol == (s.STATIC, 2001), symbol
                continue
            if symbol[0] == s.THUNK and it.contents == b"":
                meet((s.FUNCTION, symbol[1]), address)  # it is another name of what follows
            if it.kind > s.VARIABLE:
                continue
            found, skip = bytearray(made.bytes(address, len(it.contents))), []
            size += len(found)
            if it.kind != s.CODE:
                for offset, addend, target in it.references:
                    (kind, to), = made.at[address + offset]
                    value = struct.unpack_from("<Q", found, offset)[0]
                    assert kind == 0 and value == addend, it.name
                    meet(target, to)
                    skip.append((offset, 8))
            for offset, field, target in it.references if it.kind == s.CODE else ():
                at = address + offset
                told = made.at.get(at, [])
                word = struct.unpack_from("<I", found, offset)[0]
                if field == s.BRANCH:
                    if told:
                        to = told[0][1]
                    else:
                        to = at + 4 * ((word & 0x3FFFFFF ^ 0x2000000) - 0x2000000)
                    assert word >> 26 == struct.unpack_from("<I", it.contents, offset)[0] >> 26, it.name
                elif field == s.ADDRESS:
                    (_, to), = told
                    (_, low), = made.at[at + 4]
                    assert to == low, it.name
                    skip.append((offset, 8))
                elif field == s.WORD_LOW:
                    assert (offset + 4, s.WORD_HIGH, target) in it.references, it.name
                    if told:
                        # From the place of a symbol of the same code, and the addend makes up for it.
                        to, own = told[1][1], told[0][1]
                        assert [t[0] for t in told] == [1, 0] and struct.unpack_from("<q", found, offset)[0] == own - at, it.name
                    else:
                        to = at + struct.unpack_from("<q", found, offset)[0]
                else:
                    skip.append((offset, 4))
                    continue
                skip.append((offset, 4))
                meet(target, to)
            expected = bytearray(it.contents)
            for offset, length in skip:
                found[offset:offset + length] = expected[offset:offset + length] = bytes(length)
            assert found == expected, f"{it.name} differs"

    follow()

    # The start code goes on from there: it runs the declarations of copies, and fills in the tables of statics.
    def in_text(name):
        start, length = made.sections[0][:2]
        return {a for a in made.named.get(name, ()) if start <= a < start + length}

    def declares(it, address):
        """Whether the recipe that is pointed to at this address names what this declaration's does."""
        told = made.at.get(address, [])
        place, its = told[0][1], items[(s.RECIPE, it.symbol[1])]
        for offset, field, target in its.references:
            if field == s.WORD_LOW and target in items:
                if made.at.get(place + offset):
                    to = made.at[place + offset][1][1]
                else:
                    to = place + offset + struct.unpack("<q", made.bytes(place + offset, 8))[0]
                if places.get(target, to) != to or not {items[target].name, items[target].name + b".thunk"} & made.names.get(to, set()):
                    return False
        return True

    copies = [it for it in items.values() if s.is_copy(it)]
    there = {a for a in made.named[b"_declare_copy"] if made.at.get(a)}
    more = True
    while more:
        before = len(places)
        for it in copies:
            if it.symbol not in places:
                fit = sorted(a for a in there if declares(it, a))
                for a in fit:
                    # Some have the same names, for other types. The wrong one of those doesn't have the same code.
                    known = dict(places), size
                    try:
                        meet(it.symbol, a)
                        follow()
                    except AssertionError:
                        if a == fit[-1]:
                            raise
                        places.clear()
                        places.update(known[0])
                        size = known[1]
                        pending.clear()
                    else:
                        there.discard(a)
                        break
        for symbol in list(places):
            if symbol[0] == s.STATIC and (s.RECIPE, symbol[1]) in items and (s.RECIPE, symbol[1]) not in places:
                its = in_text(items[(s.RECIPE, symbol[1])].name)
                assert len(its) == 1, f"{items[symbol].name} has its recipe at {its}"
                meet((s.RECIPE, symbol[1]), its.pop())
                follow()
        more = len(places) > before
    assert not there, f"{len(there)} declarations of copies are no known ones"
    numbers = {symbol[1] for symbol in places}
    for it in copies:
        named = {t[1] for t in items[(s.RECIPE, it.symbol[1])].targets() if t[0] not in (s.RUNTIME, s.MARKER)}
        named -= {n for n in named if s.child(n, b"declares it") == it.symbol[1]} | {it.symbol[1]}
        assert it.symbol in places or not named <= numbers, "a copy that is of use is gone"

    # What something can tell apart by its address.
    apart = {}
    for symbol, address in places.items():
        it = items.get(symbol)
        is_named = it is not None and not s.has_no_name(it) and (it.contents if it.kind <= s.VARIABLE else True)
        if symbol[0] in (s.RECIPE, s.DESCRIPTORS, s.LOCAL, s.SHORTCUT, s.RUNTIME) or symbol[0] == s.STATIC and is_named:
            assert address not in apart, f"{symbol} and {apart[address]} are at one place"
            apart[address] = symbol
    print(f"{len(places)} items, {size} bytes before they were joined: each is where its references lead")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        compare(sys.argv[1])
    else:
        for test in (unused_goes, same_becomes_one, identity_stays, calls_lead_there, copies_wait, one_adapter, constants_pack,
                     another_compiler, written_as_read):
            test()
            print("ok ", test.__name__)
