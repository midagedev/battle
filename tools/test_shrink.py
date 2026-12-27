#!/usr/bin/env python3
"""test_shrink.py                  tests of shrink.py on made-up objects
test_shrink.py FOLDER           after an OPT=1 build into FOLDER, such as out/build-opt: whether FOLDER/linked.o is the program
                                that the crates' objects are, item by item

The second one doesn't trust shrink.py with more than reading the objects. It starts at main, in the objects and in what
the link wrote, and follows both: the instructions are the same, and each reference leads to the place of what it led to
before. In a function they are the same in the order in which they run, wherever a jump goes. An item has one place, and two
items that something can tell apart by their addresses have two."""
import bisect
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shrink as s  # noqa: E402

RET, STEP = struct.pack("<I", 0xD65F03C0), struct.pack("<I", 0x91000400)  # ret, and add x0, x0, #1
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
    _, rest, _, known = program(function(1, RET), function(2, STEP + RET, [(0, s.BRANCH, f(3))]), function(3, RET + RET), calls=[f(1)])
    assert names(known) == [{"top::main"}, {"f1"}], names(known)


def same_becomes_one():
    # 1 and 2 call each other, and so do 3 and 4. 5 differs in what 6 is, two calls away.
    pairs = [function(a, CALL + RET, [(0, s.BRANCH, f(b))]) for a, b in ((1, 2), (2, 1), (3, 4), (4, 3), (5, 6))]
    _, _, _, known = program(*pairs, function(6, CALL + RET, [(0, s.BRANCH, f(7))]), function(7, STEP + RET), calls=[f(n) for n in range(1, 6)])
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
    far = function(3, STEP * 5 + RET)
    _, rest, _, known = program(function(1, STEP + CALL + RET, [(4, s.BRANCH, f(3))]), far, recipe(12, references=[(s.RECIPE, 13)]),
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
             recipe(own, references=[(s.RECIPE, 40), (s.RECIPE, 41), f(copy)]), recipe(40), recipe(41), function(copy, STEP + STEP + RET)]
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
    # Two tables with names stay two, also if they hold the same.
    _, new = s.pack(b"same" * 3, {1: (0, 4, 1), 2: (4, 4, 1), 3: (8, 4, 1)}, {}, {1, 2})
    assert new[1] != new[2] and new[3] in (new[1], new[2]), new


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


def words(*those):
    return struct.pack("<%dI" % len(those), *those)


def tightened(code, references=()):
    it = function(1, code, references)
    s.tighten(it)
    return it.contents, it.references


def equal(over):
    return 0x54000000 | (over & 0x7FFFF) << 5  # b.eq


def over(count):
    return 0x14000000 | count & 0x3FFFFFF  # b


A, B, C, R = 0x91000400, 0x91000421, 0x91000442, 0xD65F03C0  # add x0, x0, #1 and such
NOP = 0xD503201F


def free_words_go():
    # if equal { a } else { b }; c; and what nothing comes to
    assert tightened(words(equal(4), NOP, A, over(2), B, C, 0xAA0303E3, R, 0)) == (words(equal(4), A, C, R, B, over(-3)), [])
    # Half of a register that is moved to itself makes the rest of it zero.
    assert tightened(words(0x2A0303E3, NOP, R)) == (words(0x2A0303E3, R), [])
    # A condition that only goes over a jump goes where that did, if the other doesn't hold.
    assert tightened(words(A, equal(3), NOP, over(-3), R)) == (words(A, 0x54000001 | (-1 & 0x7FFFF) << 5, R), [])


def ends_are_shared():
    end = [A, B, C, R]
    code, _ = tightened(words(equal(7), NOP, C, *end, B, *end))
    assert code == words(equal(6), C, *end, B, over(-5)), code.hex()
    # Not the second half of taking an address: what comes from the first differs.
    take = [0x90000000, 0x91000000, B, R]
    references = [(8, s.ADDRESS, (s.STATIC, 1)), (28, s.ADDRESS, (s.STATIC, 2))]
    code, after = tightened(words(equal(7), NOP, *take, NOP, *take), references)
    assert code == words(equal(5), *take, *take) and [it[0] for it in after] == [4, 20], code.hex()


def runtime_is_near():
    # cmp x6, x27; b.ge over the jump to a routine
    looks = words(0xEB1B00DF, 0x5400004A, 0x14000000)
    routine = s.RUNTIME, 3, 0
    far = [function(n, looks + words(*[A + n] * 150_000, R), [(8, s.BRANCH, routine)]) for n in range(1, 4)]
    _, rest, _, known = program(*far, calls=[f(1), f(2), f(3)])
    text, places, jumps = b"".join(it.contents for it in rest[:len(known["units"])]), {}, []
    for _, _, those in known["units"]:
        places.update((called[0], at) for at, called in those)
    near = {at for name, at in places.items() if name.startswith("near#")}
    for n in range(1, 4):
        at = places["f%d" % n] + 4
        word = struct.unpack_from("<I", text, at)[0]
        assert word & 0xFF00001F == 0x5400000B, hex(word)  # b.lt
        jumps.append(at + distance(word))
    assert len(near) == 2 and set(jumps) == near, (near, jumps)
    assert [(offset, target) for offset, field, target in rest[0].references if field == s.BRANCH] == [(at, routine) for at in sorted(near)]


def tables_stay():
    # adr x8, there; add x8, x8, x6, lsl #2; br x8; there: b one; b two
    code = words(0x10000068, 0x8B060908, 0xD61F0100, over(2), over(3), NOP, R, A, R)
    assert tightened(code)[0] == words(0x10000068, 0x8B060908, 0xD61F0100, over(2), over(2), R, A, R)


def few_become_one():
    zero = [0xCA0500A5, 0xEA0500BF, 0xD3407CA5]  # eor x5, x5, x5; tst x5, x5; ubfx x5, x5, #0, #32
    upper = [0x6E044418, 0x6E0C6418, 0x6E144418, 0x6E1C6418]  # mov.s v24[0], v0[2] and on
    store = [0xF90007E1, 0xF9000BE2]  # str x1, [sp, #8]; str x2, [sp, #16]
    load = [0x3DC00861, 0x3DC00462]  # ldr q1, [x3, #32]; ldr q2, [x3, #16]
    for those, one in ((zero, 0xEA1F03E5), (upper, 0x4E180418), (store, 0xA9008BE1), (store[::-1], 0xA9008BE1), (load, 0xAD408462)):
        assert tightened(words(*those, R))[0] == words(one, R), hex(one)
        assert those in stands_for(one), hex(one)
    move = 0xAA0303E1  # mov x1, x3; and lsr x1, x1, #1, subs x1, x1, x2, and csel x1, x1, x2, hs become those of x3
    for word, one in ((0xD341FC21, 0xD341FC61), (0xEB020021, 0xEB020061), (0x9A822021, 0x9A822061)):
        assert tightened(words(move, word, R))[0] == words(one, R), hex(one)
        assert [move, word] in stands_for(one), hex(one)
    for those, few in (([move, 0xEA01003F], [0xEA030061]),  # mov x1, x3; tst x1, x1
                       ([0x0B0263E1, 0x6A01003F], [0x2B0263E1]),  # add w1, wzr, w2, lsl #24; tst w1, w1
                       ([0xF2401461, 0xD3407C21], [0xF2401461]),  # ands x1, x3, #0x3f; ubfx x1, x1, #0, #32
                       ([0xD2800001, 0x1A9F07F1, 0xB3401E21], [0x1A9F07F1, 0x1A9F07E1])):  # mov x1, #0; cset w17, ne; bfxil x1, x17, #0, #8
        assert tightened(words(*those, R))[0] == words(*few, R), hex(few[0])
        assert those in stands_for(*few), hex(few[0])
    for those in ([0xF2408061, 0xD3407C21], [0xF24014C1, 0xD3407C22], [0xAA0303E1, 0x6A01003F], [0xD2800001, 0x1A9F07F0, 0xB3401E21],
                  [0xD2800011, 0x1A9F07F1, 0xB3401E31]):  # 33 ones, another register, half of it, and another in between
        assert tightened(words(*those, R))[0] == words(*those, R), hex(those[1])
    for word in (0xEB010021, 0xD341FC22, 0xD341FC41, 0x91000421, 0xEB22C021):  # it is needed twice, or after it, or isn't read
        assert tightened(words(move, word, R))[0] == words(move, word, R), hex(word)
    # Another register or place, a base that the first one loads, one register for both, and a jump to between them.
    for those in (zero[:2] + [0xD3407CA6], upper[:3] + [0x6E1C6438], [store[0], 0xF9000FE2], [store[0], 0xF9000862],
                  [0xF9400063, 0xF9400461], [0xF9400061, 0xF9400461], [0xF9010000, 0xF9010401]):
        assert tightened(words(*those, R))[0] == words(*those, R), those
    assert stands_for(0xA9400463) == [[0xF9400461, 0xF9400063]], "ldp x3, x1, [x3]"
    code = words(store[0], store[1], equal(-1), R)
    assert tightened(code)[0] == code


def unknown_stays():
    for odd in (0x34000040, 0x36000040, 0x58000040, 0x10000040, 0x90000000, 0xD61F0100, 0x5400004E):
        code = words(NOP, odd, NOP, A, R)
        assert tightened(code)[0] == code, hex(odd)
    for code in (words(NOP, A), words(NOP, over(9), R), words(NOP, over(-2), R)):
        assert tightened(code)[0] == code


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
        self.starts = sorted(self.names)
        for address, _, _, _, relocations, number in self.sections:
            for n in range(number):
                place, word = struct.unpack_from("<iI", data, relocations + 8 * n)
                if word >> 28 != 10:
                    self.at.setdefault(address + place, []).append((word >> 28, self.values[word & 0xFFFFFF]))

    def after(self, address):
        """Where the next one begins."""
        return self.starts[bisect.bisect(self.starts, address)]

    def word(self, address):
        return struct.unpack("<I", self.bytes(address, 4))[0]

    def goes(self, address, word):
        """Where a jump or call leads."""
        told = self.at.get(address)
        return told[0][1] if told else address + distance(word)

    def bytes(self, address, size):
        for start, length, offset, _, _, _ in self.sections[:3]:
            if start <= address and address + size <= start + length:
                return self.data[offset + address - start:offset + address - start + size]
        raise AssertionError(f"nothing is written at {address:#x}")


def distance(word):
    """In bytes, of a b, bl or b.cond."""
    bits, value = (26, word) if word >> 26 & 31 == 5 else (19, word >> 5)
    value &= (1 << bits) - 1
    return 4 * (value - (1 << bits) if value >> bits - 1 else value)


def stands_for(word, after=0):
    """The instructions that shrink.py writes this one for, in each order that they can have had. For one it writes two, and
    `after` is the second."""
    first, base, second, place = word & 31, word & 0x3E0, word >> 10 & 31, word >> 15 & 127
    if word & 0xFFFFFFE0 == 0xEA1F03E0:  # ands x, xzr, xzr
        return [[0xCA000000 | first * 0x10021, 0xEA00001F | first * 0x10020, 0xD3407C00 | first * 0x21]]
    source = base >> 5
    if source != first and 31 not in (source, first) and (word & 0xFFC00000 in (0xD3400000, 0x93400000) or word >> 16 & 31 != first and (
            word & 0x9F200000 == 0x8B000000 & 0x9F200000 or word & 0xFFE00C00 == 0x9A800000)):
        return [[0xAA0003E0 | source << 16 | first, word & ~0x3E0 | first << 5]]  # mov a, b, and then the same with a
    if word & 0xFFE0FC00 == 0xEA000000 and word >> 16 & 31 == source and 31 not in (source, first):  # ands a, b, b
        return [[0xAA0003E0 | source << 16 | first, 0xEA00001F | first << 16 | first << 5]]
    if word & 0xFFE003E0 == 0x2B0003E0 and first != 31:  # adds a, wzr, b, lsl #n
        return [[word & ~(1 << 29), 0x6A00001F | first << 16 | first << 5]]
    if word & 0xFFFF0FE0 == 0x1A9F07E0 and first == 17:  # cset w17: with the one behind it
        return [[0xD2800000 | after & 31, word, 0xB3401E20 | after & 31]] if after & ~31 == word & ~31 and after & 31 not in (17, 31) else []
    if word & 0xFFFF8000 == 0xF2400000 and first != 31:  # ands a, b, #ones, up to 32 of them
        return [[word, 0xD3407C00 | first << 5 | first]]
    if word & 0xFFFFFC00 == 0x4E180400:  # dup.2d a, b[1]
        return [[lane | base | first for lane in (0x6E044400, 0x6E0C6400, 0x6E144400, 0x6E1C6400)]] if base >> 5 != first else []
    for pair, one in ((0xA9000000, 0xF9000000), (0x29000000, 0xB9000000), (0xAD000000, 0x3D800000),
                      (0x6D000000, 0xFD000000), (0x2D000000, 0xBD000000)):
        if word & 0xFF800000 == pair and place < 64:
            one |= word & 1 << 22 | base
            low, high = one | place << 10 | first, one | place + 1 << 10 | second
            if not word & 1 << 22:
                return [[low, high], [high, low]]
            # What the first one loads isn't where the second one looks, nor where it goes.
            general = not word & 1 << 26
            return [those for those in ([low, high], [high, low]) if first != second and not (general and those[0] & 31 == base >> 5)]
    return []


def runs_alike(it, made, address, meet):
    """Follows a function's instructions in both, as they run, and gives how many there are. At a condition it follows both
    ways, and it ends where it has been with the same two places."""
    code, end = struct.unpack("<%dI" % (len(it.contents) // 4), it.contents), made.after(address)
    refers = {offset // 4: (field, target) for offset, field, target in it.references}
    pending, been = [(0, address)], set()

    def nothing(word):
        return word == NOP or word & 0xFFE0FFE0 == 0xAA0003E0 and word & 31 == word >> 16 & 31

    def cuts(word):
        """ubfx x, x, #0, #32, of what it makes."""
        return 0xD3407C00 | (word & 31) * 0x21

    def follows(there):
        return made.word(there + 4) if there + 4 < end else 0

    def past(here):
        """The next instruction that does something, or None if there never is one."""
        seen = set()
        while nothing(code[here]) or code[here] >> 26 == 5 and here not in refers:
            if here in seen:
                return None
            seen.add(here)
            here += distance(code[here]) // 4 if code[here] >> 26 == 5 else 1
        return here

    while pending:
        here, there = pending.pop()
        led = there
        # Past what does nothing, and past jumps in the function. One that never leaves those has to be so in both.
        here = past(here)
        seen, begins = set(), False
        while address <= there < end and there not in seen:
            word = made.word(there)
            if word >> 26 != 5 and not nothing(word) or word >> 26 == 5 and not address <= (made.goes(there, word)) < end:
                break
            seen.add(there)
            there = made.goes(there, word) if word >> 26 == 5 else there + 4
            begins = begins or there == address
        if here is None:
            assert there in seen, f"{it.name} goes on for ever only before"
            continue
        if not address <= there < end and there == led:
            # A condition led to a jump elsewhere, and the function itself has that jump.
            assert made.word(there) >> 26 == code[here] >> 26 == 5 and here in refers, f"{it.name} leaves at {there:#x}"
            meet(refers[here][1], made.goes(there, made.word(there)))
            continue
        if (here, there) in been:
            continue
        been.add((here, there))
        word = code[here]
        if word >> 26 == 5 and begins:
            meet(refers[here][1], address)  # it is the function itself, or one that is the same
            continue
        assert address <= there < end and there not in seen, f"{it.name} leaves at {there:#x}"
        other = made.word(there)
        if word & 0xFF000010 == 0x54000000:
            ways = here + distance(word) // 4, here + 1
            if other & 0xFF000010 == 0x54000000 and (other ^ word) & 15 < 2:
                if (other ^ word) & 1:
                    ways = ways[::-1]
                pending += (ways[0], there + distance(other)), (ways[1], there + 4)
            else:
                pending += (ways[0], there), (ways[1], there)  # then both have to go on alike
        elif here in refers:
            field, target = refers[here]
            if field == s.BRANCH:
                assert other >> 26 == word >> 26, it.name
                meet(target, made.goes(there, other))
                step = 1
            else:
                assert field == s.ADDRESS and (word, code[here + 1]) == (other, made.word(there + 4)), it.name
                (_, to), = made.at[there]
                (_, low), = made.at[there + 4]
                assert to == low, it.name
                meet(target, to)
                step = 2
            if word >> 26 != 5:
                pending.append((here + step, there + 4 * step))
        elif word != other and (few := next((those for those in stands_for(other, follows(there)) if those[0] == word), None)):
            for expected in few:
                here = past(here)
                assert here is not None and here not in refers and code[here] == expected, f"{it.name} differs at {4 * here:#x}"
                here += 1
            assert there not in made.at, it.name
            pending.append((here, there + (8 if few[0] >> 23 == 0x1A5 else 4)))  # the two that start with a mov x, #0
        else:
            assert word == other and there not in made.at, f"{it.name} differs at {4 * here:#x} and {there - address:#x}"
            if word & 0xFFFFFC1F == 0xD61F0000:
                # From the adr on, both are the same, so both have their table right behind.
                back = next(n for n in range(1, 9) if code[here - n] & 0x9F000000 == 0x10000000)
                assert code[here - back] & 0xFFFFE0 == (back + 1) << 5, it.name
                assert all(made.word(there - 4 * n) == code[here - n] for n in range(1, back + 1)), it.name
                one, two = here + 1, there + 4
                while one < len(code) and code[one] >> 26 == 5 and one not in refers:
                    assert two < end and made.word(two) >> 26 == 5, it.name
                    pending.append((one, two))
                    one, two = one + 1, two + 4
            elif word != 0xD65F03C0 and stands_for(word)[:1] == [[word, cuts(word)]] and code[here + 1] == cuts(word) != follows(there):
                pending.append((here + 2, there + 4))  # cutting what is short anyway
            elif word != 0xD65F03C0 and word & 0xFFE0001F != 0xD4200000 and word >> 16:
                pending.append((here + 1, there + 4))
    return 4 * len(code)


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
                    end = made.after(address)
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
            if symbol[0] in (s.FUNCTION, s.THUNK) and it.contents:
                size += runs_alike(it, made, address, meet)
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
                     free_words_go, ends_are_shared, runtime_is_near, tables_stay,
                     few_become_one, unknown_stays,
                     another_compiler, written_as_read):
            test()
            print("ok ", test.__name__)
