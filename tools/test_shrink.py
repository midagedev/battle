#!/usr/bin/env python3
"""test_shrink.py                  tests of shrink.py on made-up objects
test_shrink.py spoil FOLDER [N]  changes N single bits of what that build made, and says which of the changes the next one lets through
test_shrink.py run FOLDER [N]    runs N functions before and after with the same made-up numbers: see runs.py
test_shrink.py FOLDER           after an OPT=1 build into FOLDER, such as out/build-opt: whether FOLDER/linked.o is the program
                                that the crates' objects are, item by item

The second one doesn't trust shrink.py with more than reading the objects. It starts at main, in the objects and in what
the link wrote, and follows both: the instructions are the same, and each reference leads to the place of what it led to
before. In a function they are the same in the order in which they run, wherever a jump goes. An item has one place, and two
items that something can tell apart by their addresses have two."""
import bisect
import collections
import glob
import multiprocessing
import os
import random
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flow  # noqa: E402
import runs  # noqa: E402
import same  # noqa: E402
import shrink as s  # noqa: E402

RET, STEP = struct.pack("<I", 0xD65F03C0), struct.pack("<I", 0x91000400)  # ret, and add x0, x0, #1
CALL, JUMP = struct.pack("<I", 0x94000000), struct.pack("<I", 0x14000000)
TAKE = struct.pack("<II", 0x90000000, 0x91000000)  # adrp and add


SAYS_ALL = os.environ.get("ALL")  # goes on after a function that differs, and says at the end which do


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


def tightened(code, references=(), is_lessened=False):
    blocks = s.tightened(function(1, code, references), is_lessened)
    now = blocks and s.written(*blocks)
    return now if now and len(now[0]) < len(code) else (code, list(references))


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
    # sub x6, sp, #4096; cmp x6, x27; b.ge over the jump; sub sp, sp, #4096
    looks = words(0xD14007E6, 0xEB1B00DF, 0x5400004A, 0x14000000, 0xD14007FF)
    routine = s.RUNTIME, 1, 0
    # Then movk x0, #number, lsl #n, never the same few in a row, or that would become a function of its own.
    far = [function(n, looks + words(*(0xF2800000 | (k * (2 * n + 1) & 0x3FFFF) << 5 for k in range(150_000)), 0x914007FF, R),
                    [(12, s.BRANCH, routine)]) for n in range(1, 4)]
    _, rest, _, known = program(*far, calls=[f(1), f(2), f(3)])
    text, places, jumps = b"".join(it.contents for it in rest[:len(known["units"])]), {}, []
    for _, _, those in known["units"]:
        places.update((called[0], at) for at, called in those)
    near = {at for name, at in places.items() if name.startswith("near#")}
    for n in range(1, 4):
        at = places["f%d" % n] + 8
        word = struct.unpack_from("<I", text, at)[0]
        assert word & 0xFF00001F == 0x5400000B, hex(word)  # b.lt
        jumps.append(at + distance(word))
    assert len(near) == 2 and set(jumps) == near, (near, jumps)
    assert [(offset, target) for offset, field, target in rest[0].references if field == s.BRANCH] == [(at, routine) for at in sorted(near)]


def tables_stay():
    # adr x8, there; add x8, x8, x6, lsl #2; br x8; there: b one; b two
    code = words(0x10000068, 0x8B060908, 0xD61F0100, over(2), over(3), NOP, R, A, R)
    assert tightened(code)[0] == words(0x10000068, 0x8B060908, 0xD61F0100, over(2), over(2), R, A, R)


def do_alike(those, others):
    """Whether instructions that follow each other leave all registers, flags and memory as the others do."""
    t, sides = same.Terms(), []
    for some in (those, others):
        side = same.Side()
        side.x, side.v = [t.make(64, "start", r) for r in range(33)], [t.make(128, "given", r) for r in range(32)]
        side.stack, side.writes, side.reads, side.count = {}, t.make(0, "nothing"), t.make(0, "nothing"), 0
        sides.append(side)
    start = sides[0].x[31]
    for some, side in zip((those, others), sides):
        for word in some:
            same.does(t, side, same.MEANING(word), start, set())
    one, other = sides
    return (one.x, one.v, one.writes, one.reads) == (other.x, other.v, other.writes, other.reads)


def few_become_one():
    zero = [0xCA0500A5, 0xEA0500BF, 0xD3407CA5]  # eor x5, x5, x5; tst x5, x5; ubfx x5, x5, #0, #32
    upper = [0x6E044418, 0x6E0C6418, 0x6E144418, 0x6E1C6418]  # mov.s v24[0], v0[2] and on
    store = [0xF90007E1, 0xF9000BE2]  # str x1, [sp, #8]; str x2, [sp, #16]
    load = [0x3DC00861, 0x3DC00462]  # ldr q1, [x3, #32]; ldr q2, [x3, #16]
    for those, one in ((zero, 0xEA1F03E5), (upper, 0x4E180418), (store, 0xA9008BE1), (store[::-1], 0xA9008BE1), (load, 0xAD408462)):
        assert tightened(words(*those, R))[0] == words(one, R), hex(one)
        assert do_alike(those, [one]), hex(one)
    move = 0xAA0303E1  # mov x1, x3; and lsr x1, x1, #1, subs x1, x1, x2, and csel x1, x1, x2, hs become those of x3
    for word, one in ((0xD341FC21, 0xD341FC61), (0xEB020021, 0xEB020061), (0x9A822021, 0x9A822061)):
        assert tightened(words(move, word, R))[0] == words(one, R), hex(one)
        assert do_alike([move, word], [one]), hex(one)
    for those, few in (([move, 0xEA01003F], [0xEA030061]),  # mov x1, x3; tst x1, x1
                       ([0x0B0263E1, 0x6A01003F], [0x2B0263E1]),  # add w1, wzr, w2, lsl #24; tst w1, w1
                       ([0xF2401461, 0xD3407C21], [0xF2401461]),  # ands x1, x3, #0x3f; ubfx x1, x1, #0, #32
                       ([0xD2800001, 0x1A9F07F1, 0xB3401E21], [0x1A9F07F1, 0x1A9F07E1])):  # mov x1, #0; cset w17, ne; bfxil x1, x17, #0, #8
        assert tightened(words(*those, R))[0] == words(*few, R), hex(few[0])
        assert do_alike(those, few), hex(few[0])
    for those in ([0xF2408061, 0xD3407C21], [0xF24014C1, 0xD3407C22], [0xAA0303E1, 0x6A01003F], [0xD2800001, 0x1A9F07F0, 0xB3401E21],
                  [0xD2800011, 0x1A9F07F1, 0xB3401E31]):  # 33 ones, another register, half of it, and another in between
        assert tightened(words(*those, R))[0] == words(*those, R), hex(those[1])
    for word in (0xEB010021, 0xD341FC22, 0xD341FC41, 0x91000421, 0xEB22C021):  # it is needed twice, or after it, or isn't read
        assert tightened(words(move, word, R))[0] == words(move, word, R), hex(word)
    # Another register or place, a base that the first one loads, one register for both, and a jump to between them.
    for those in (zero[:2] + [0xD3407CA6], upper[:3] + [0x6E1C6438], [store[0], 0xF9000FE2], [store[0], 0xF9000862],
                  [0xF9400063, 0xF9400461], [0xF9400061, 0xF9400461], [0xF9010000, 0xF9010401]):
        assert tightened(words(*those, R))[0] == words(*those, R), those
    assert not do_alike([0xF9400063, 0xF9400461], [0xA9400463]), "ldp x3, x1, [x3]"
    code = words(store[0], store[1], equal(-1), R)
    assert tightened(code)[0] == code


def unknown_stays():
    for odd in (0x34000040, 0x36000040, 0x58000040, 0x10000040, 0x90000000, 0xD61F0100, 0x5400004E):
        code = words(NOP, odd, NOP, A, R)
        assert tightened(code)[0] == code, hex(odd)
    for code in (words(NOP, A), words(NOP, over(9), R), words(NOP, over(-2), R)):
        assert tightened(code)[0] == code


class Made:
    """A function at 4096 for same.py, that refers to nothing."""

    def __init__(self, *all):
        self.all = all

    def word(self, at):
        return self.all[(at - 4096) // 4]

    def after(self, at):
        return 4096 + 4 * len(self.all)

    def goes(self, at, word):
        return at + distance(word)

    def is_part(self, at):
        return False

    def met(self, start, end):
        return ()


def room_is_kept():
    """That test_shrink itself sees when a look at the stack is missing."""
    def one(address, asks, deepest, *leads, lost=False):
        it = Found.__new__(Found)
        it.address, it.asks, it.deepest, it.leads, it.lost, it.name = address, asks, deepest, set(leads), lost, b"%d" % address
        return it

    def holds(*all):
        try:
            room(all, {3}, {1}, {90})
            return True
        except AssertionError:
            return False

    main, last = one(1, 64, 64, (2, 64), (90, 64)), one(3, None, 500, lost=True)
    assert holds(main, one(2, None, 1000, (3, 1000), (90, 1000), lost=True), last)
    assert holds(main, one(2, 1000, 1000, (3, 1000), (2, 1000), (80, 1000)), last), "it looks, so all is as before"
    for at, bad in enumerate((one(2, None, 1000, (80, 0), lost=True),  # to C
                              one(2, None, 1000, (2, 0), lost=True), one(2, None, 2900, (3, 2600), lost=True),
                              one(2, None, 1000, (None, 2600), lost=True), one(2, 999, 1000, lost=True), one(2, None, 3073))):
        assert not holds(main, bad, last), at
    assert not holds(one(1, None, 64, lost=True), last), "C calls it"


PUSH, POP = 0xA9BF7BFD, 0xA8C17BFD  # stp x29, x30, [sp, #-16]! and the ldp


def less_is_done():
    """What goes on around an instruction, and that it does the same."""
    cset, cmp = 0x9A9F17E1, 0xF100041F  # cset x1, eq; cmp x0, #1
    for before, after in (
            ([0xAA0003E9, 0x91000520, R], [0x91000400, R]),  # mov x9, x0; add x0, x9, #1: of x0 itself
            ([0xD2800021, 0xD2800021, R], [0xD2800021, R]),  # mov x1, #1, twice
            ([0xD2800049, 0xCB090000, R], [0xD1000800, R]),  # mov x9, #2; sub x0, x0, x9: with the number
            ([0xF100001F, equal(2), A, R], [0xB4000040, A, R]),  # cmp x0, #0; b.eq: cbz
            ([cmp, 0x9A9F17E9, 0xF100013F, equal(2), A, R], [cmp, 0x54000041, A, R]),  # cset x9, eq; cmp x9, #0; b.eq: b.ne
            ([0xF100001F, 0x5400004B, A, R], [0xB7F80040, A, R]),  # cmp x0, #0; b.lt: tbnz x0, #63
            ([0xF90003E0, 0xF94003E9, 0x8B090021, R], [0xF90003E0, 0x8B000021, R]),  # str x0, [sp]; ldr x9, [sp]; add x1, x1, x9
            ([0xB9400009, 0xD3407D21, R], None),  # ldr w9, [x0]; ubfx x1, x9, #0, #32: a load isn't left out, but x1 is x9
            ([0xF9400009, R], None), ([0xF9000020, 0xF9000020, R], None),  # what isn't on its own stack is read and written
            ([cset, 0xF100043F, R], None)):  # x1 can be of use to whoever called
        now = tightened(words(*before), is_lessened=True)[0]
        assert after is None or now == words(*after), [hex(word) for word in struct.unpack("<%dI" % (len(now) // 4), now)]
        start = [0xF100001F] if before[0] == cset else []  # some flags
        assert is_same(start + before, start + [*struct.unpack("<%dI" % (len(now) // 4), now)]), [hex(word) for word in before]
        assert after or before == [*struct.unpack("<%dI" % (len(now) // 4), now)] or before[0] in (0xB9400009, cset)


def looks_go():
    """Which functions still look whether the stack has room."""
    def looking(name, size, *calls, called=None):
        # sub x6, sp, #size; cmp x6, x27; b.ge over the jump; then push, and make room
        code = [0xD10003E6 | size + 16 << 10, 0xEB1B00DF, 0x5400004A, 0, PUSH, 0xD10003FF | size << 10, *[0x94000000] * len(calls),
                0x910003FF | size << 10, POP, R]
        return function(name, words(*code[:3], JUMPS, *code[4:]), [(12, s.BRANCH, (s.RUNTIME, 1, 0))] +
                        [(24 + 4 * n, s.BRANCH, it) for n, it in enumerate(calls)], called=called)

    puts = s.FUNCTION, s.child(s.root(b"extern"), b"c::puts::adapter")
    fill = s.RUNTIME, 13, 0
    those = [looking(1, 1008, f(2), fill), looking(2, 512, called=b"top::two"), looking(3, 32, puts), looking(4, 32, f(4)), looking(5, 1600, f(1)),
             looking(6, 32, f(3))]
    _, rest, _, known = program(*those, calls=[f(n) for n in range(1, 7)])
    text, looks = b"".join(it.contents for it in rest[:len(known["units"])]), {}
    for _, _, its in known["units"]:
        for at, called in its:
            for name in called:
                looks[name] = struct.unpack_from("<I", text, at)[0] & 0xFF8003FF == 0xD10003E6
    assert not looks["f1"] and not looks["top::two"], "they are shallow, and so is what they call"
    assert looks["f3"] and not looks["f6"], "one leads to C, and what calls that is shallow"
    assert looks["f4"] and looks["f5"], "one calls itself, and one goes too deep"


def rows_are_shared():
    """What is there several times becomes a function, but not where time matters or the way back would be lost."""
    row = [0xF9000001 | n << 10 for n in range(6)]  # str x1, [x0, #8 * n]
    def those(name):
        framed = [function(n, words(PUSH, A + n, *row, 0x91000C00 + (n << 10), POP, R), called=name % n) for n in range(1, 5)]
        return framed + [function(9, words(A, *row, B, R), called=name % 9)]

    _, rest, _, known = program(*those(b"top::f%d"), calls=[f(1), f(2), f(3), f(4), f(9)])
    called = [name for _, _, its in known["units"] for _, names in its for name in names]
    assert called.count("outlined#0") == 1
    size = sum(len(it.contents) for it in rest)
    _, rest, _, known = program(*those(b"core::f%d"), calls=[f(1), f(2), f(3), f(4), f(9)])
    assert "outlined#0" not in [name for _, _, its in known["units"] for _, names in its for name in names]
    assert size < sum(len(it.contents) for it in rest)


def is_same(before, after):
    try:
        same.Function(same.Before(words(*before), []), Made(*after), 4096, lambda symbol: []).check()
        return True
    except same.Differs:
        return False


def same_sees():
    """That same.py takes what does the same for that, and nothing else. Each is a function, before and after."""
    push, pop = PUSH, POP
    keep, back = 0xF90007F3, 0xF94007F3  # str x19, [sp, #8]; ldr x19, [sp, #8]
    room, gone, put = 0xD10043FF, 0x910043FF, 0xAA0003F3  # sub sp, sp, #16; add sp, sp, #16; mov x19, x0
    uses = [push, room, keep, put, 0x91000660, back, gone, pop, R]  # with add x0, x19, #1
    assert is_same(uses, uses)
    for at in range(len(uses) - 1):
        assert not is_same(uses, uses[:at] + uses[at + 1:]), f"without {uses[at]:#x}"
    assert not is_same(uses, uses[:5] + [0xF94003F3] + uses[6:]), "x19 from another place"
    assert not is_same(uses, uses[:4] + [0x91000A60] + uses[5:]), "another number"
    add, one, other = 0x91000400, 0xF9000001, 0xF9000002  # add x0, x0, #1; str x1, [x0]; str x2, [x0]
    for before, after, holds in (
            ([one, other, R], [other, one, R], False),  # which is written last
            ([one, other, R], [other, R], False),  # what is written over could have been read by another
            ([one, 0xF9000402, R], [0xF9000402, one, R], True),  # next to each other, so stp does both
            ([0xF9400003, R], [R], False),  # a load is seen, even if nothing uses it
            ([0xF9400003, 0xF9400003, R], [0xF9400003, R], False),
            ([0xD2800009, R], [R], True),  # x9 is of use to nobody
            ([0xD2800001, R], [R], False),  # x1 can be a part of what it gives
            ([0x8B0903E0, R], [0x8B0903E0, R], False),  # it reads x9, which nobody has set: add x0, xzr, x9
            ([0xF100001F, 0x9A9F17E0, R], [0xEA00001F, 0x9A9F17E0, R], True),  # cmp x0, #0 and tst, and then eq
            ([0xF100001F, 0x9A9F37E0, R], [0xEA00001F, 0x9A9F37E0, R], False),  # and then hs, as only cmp says so
            ([0x54000040, add, R], [0x54000040, add, R], False),  # a condition that nobody has set
            ([0xB4000040, add, R], [0xB4000040, add, R], True),  # cbz
            ([0xB4000040, add, R], [0xB5000040, add, R], False),
            ([0xEA00001F, equal(2), add, R], [0xB4000040, add, R], True),
            ([0x2A0003E0, 0xB4000040, add, R], [0x34000060, 0x2A0003E0, add, R], False),  # mov w0, w0 is left out on one way
            ([0xD1000400, 0xB5FFFFE0, R], [0xD1000400, 0xB5FFFFE0, R], True),  # a loop
            ([0xD1000400, 0xB5FFFFE0, R], [0xD1000800, 0xB5FFFFE0, R], False),
            ([0xD2800000, JUMPS, R], [0xD2800000, JUMPS, R], True),  # it stays there for ever
            ([0xD2800000, JUMPS, R], [0xD2800000, R], False),
            ([0xD2800012, R], [0xD2800012, R], False)):  # x18
        assert is_same(before, after) == holds, [hex(word) for word in before + after]


JUMPS = 0x14000000  # to itself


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
        start, size, offset = self.sections[0][:3]
        self.text, self.words = start, struct.unpack_from("<%dI" % (size // 4), data, offset)
        self.last = None, ()
        for address, _, _, _, relocations, number in self.sections:
            for n in range(number):
                place, word = struct.unpack_from("<iI", data, relocations + 8 * n)
                if word >> 28 != 10:
                    self.at.setdefault(address + place, []).append((word >> 28, self.values[word & 0xFFFFFF]))

    def after(self, address):
        """Where the next one begins."""
        return self.starts[bisect.bisect(self.starts, address)]

    def word(self, address):
        return self.words[(address - self.text) // 4]

    def goes(self, address, word):
        """Where a jump or call leads."""
        told = self.at.get(address)
        return told[0][1] if told else address + distance(word)

    def bytes(self, address, size):
        for start, length, offset, _, _, _ in self.sections[:3]:
            if start <= address and address + size <= start + length:
                return self.data[offset + address - start:offset + address - start + size]
        raise AssertionError(f"nothing is written at {address:#x}")

    def has(self, address, contents):
        return any(start <= address and address + len(contents) <= start + size
                   and self.data.startswith(contents, offset + address - start) for start, size, offset, _, _, _ in self.sections[:2])

    # What same.py asks

    def pointed(self, address):
        """Where the two instructions there that take an address lead to."""
        (_, to), = self.at[address]
        (_, low), = self.at[address + 4]
        return to, low

    def is_part(self, address):
        """Whether what is there was a part of the functions that go there: shrink.py gives those a name of its own."""
        return any(name.startswith((b"outlined#", b"near#")) for name in self.names.get(address, ()))

    def met(self, address, end):
        """Where a jump leads to, in a function."""
        if self.last[0] != address:
            self.last = address, same.met(self, address, end)
        return self.last[1]


def distance(word):
    """In bytes, of a b, bl or b.cond."""
    bits, value = (26, word) if word >> 26 & 31 == 5 else (19, word >> 5)
    value &= (1 << bits) - 1
    return 4 * (value - (1 << bits) if value >> bits - 1 else value)


def told_apart(items, made, it, address):
    """For the symbols that a function takes the addresses of, the places that its new code points to and that have what the
    symbol has, by content or by name."""
    end, places, pending, been = made.after(address), set(), [address], set()
    while pending:
        start = pending.pop()
        if start in been:
            continue
        been.add(start)
        for at in range(start, end if start == address else made.after(start), 4):
            word = made.word(at)
            if word & 0x9F000000 == 0x90000000 and at in made.at:
                places.add(made.pointed(at)[0])
            elif word >> 26 & 31 == 5 and made.is_part(to := made.goes(at, word)):
                pending.append(to)

    def alike(symbol):
        its = items.get(symbol)
        if its is None:
            return list(places)
        if its.kind == s.CONSTANT and not its.references:
            fit = [a for a in places if made.has(a, its.contents)]
        else:
            name = its.name + (b".shortcut" if symbol[0] == s.SHORTCUT else b"")
            fit = [a for a in places if name in made.names.get(a, ())]
        return fit or list(places)

    return alike


class Found:
    """What same.py found of a function: for each reference where it leads now, and what same.Function says."""
    def __init__(self, it, address, found):
        self.leads_to = [found.meets.get(target) for _, _, target in it.references]
        self.address, self.name, self.contents = address, it.name, it.contents
        self.leads, self.deepest, self.lost, self.asks = found.leads, found.deepest, found.lost, found.asks


def check_function(items, made, it, address):
    try:
        found = same.compared(same.Before(it.contents, it.references), made, address, told_apart(items, made, it, address))
    except same.Differs as why:
        raise AssertionError(f"{it.name.decode()} at {address:#x}: {why}")
    return Found(it, address, found)


UNCHECKED = 3072  # what the compiler lets a function use below a stack's limit without a look at that


def room(found, taken, by_c, no_stack):
    """Whether each function in C still has the room on the stack that it had, and nothing else can go down past the pages that
    guard its end. The stack's limit lies 100 KiB above those, for the sake of C. A function that looks at it has all of what
    it takes above it. So this goes over the ways from one that looks to all that don't: they may take UNCHECKED together, as
    each alone always could, may not lead to C if a look was there before, and may not go in a circle.
    `taken` are the functions that a call by an address can lead to, `by_c` those that C may call, which have to look, and
    `no_stack` those of the runtime that take none."""
    known = {}
    for it in found:
        one = known.setdefault(it.address, it)
        one.lost = one.lost or it.lost  # the same code, of which one didn't look before either
    looks = {at for at, it in known.items() if it.asks is not None}
    for at, it in known.items():
        # One that still looks wherever it did is as it was, also if it takes as much as a value says.
        assert it.asks is None or not it.lost or it.deepest <= it.asks, f"{it.name.decode()} takes {it.deepest} bytes and asks for {it.asks}"
        assert not it.lost or at not in by_c, f"{it.name.decode()} is called by C and doesn't look at the stack"
    free = {at for at in known if at not in looks}
    leads = {at: [(to, depth) for where, depth in known[at].leads for to in ([where] if where is not None else sorted(taken))] for at in free}
    to_c = {at for at in free if any(to not in known and to not in no_stack for to, _ in leads[at])}
    more = True
    while more:
        those = {at for at in free - to_c if any(to in to_c for to, _ in leads[at])}
        to_c |= those
        more = bool(those)
    for at in to_c:
        assert not known[at].lost, f"{known[at].name.decode()} doesn't look at the stack, and leads to C"
    deep, open_ = {}, set()

    def depth(at):
        """The most that it and all it leads to take, up to the next look."""
        if at not in free:
            return 0
        if at not in deep:
            assert at not in open_, f"{known[at].name.decode()} leads to itself and nothing looks at the stack"
            open_.add(at)
            deep[at] = max([known[at].deepest] + [down + (by_address if to is None else depth(to)) for to, down in known[at].leads])
            open_.discard(at)
        return deep[at]

    sys.setrecursionlimit(100_000)
    # What is called by an address takes this much, with all that it calls: that is so if it follows from itself.
    by_address = 0
    most = max(free, key=depth)
    while (own := max(map(depth, free & taken), default=0)) > by_address and depth(most) <= UNCHECKED:
        by_address = own
        deep.clear()
        most = max(free, key=depth)
    assert depth(most) <= UNCHECKED, f"{known[most].name.decode()} takes {depth(most)} bytes without a look at the stack"
    return (f"{len(looks)} functions look whether the stack has room, and {sum(known[at].lost for at in free)} no longer do: "
            f"at most {depth(most)} bytes are taken without a look")


def is_clean(made, address):
    """Whether what the link or the runtime has there reads none of what same.py doesn't compare before a call: x9-x17 and the
    flags. That is what it counts on for code that isn't a function of the crates."""
    pending, been = [(address, flow.SCRATCH)], set()
    while pending:
        at, unset = pending.pop()
        while (at, unset) not in been:
            been.add((at, unset))
            word = made.word(at)
            it = same.MEANING(word)
            if it is None:
                return False
            kind, (reads, changes, _, _) = it[0], flow.about(word) or (0, 0, (), 0)
            if kind in (same.CALL, same.TRAP) or kind == same.JUMP and at in made.at:
                break
            if kind in (same.WHEN, same.ZERO, same.BIT):
                reads = flow.FLAGS if kind == same.WHEN else flow.bit(it[3])
            elif kind == same.REGISTER:
                reads = 1 << it[2]
            elif kind == same.PAGE:
                changes = 1 << it[1]
            if reads & unset:
                return False
            if kind == same.REGISTER:
                break
            unset &= ~changes
            if kind in (same.WHEN, same.ZERO, same.BIT):
                pending.append((at + 4 * it[-1], unset))
            at += 4 * it[1] if kind == same.JUMP else 4
    return True


class Workers:
    """Looks at functions in several processes, each of which has all of the objects as they were when it began."""
    def __init__(self, items, made):
        Workers.has, self.known = (items, made), {}
        self.pool = multiprocessing.get_context("fork").Pool(int(os.environ.get("JOBS") or 8))

    @staticmethod
    def one(what):
        symbol, address = what
        try:
            return check_function(*Workers.has, Workers.has[0][symbol], address)
        except AssertionError as why:
            return str(why)

    def look(self, those):
        """For symbols and their addresses. Those that have the same code and are at one place are looked at once: where
        their references lead has to be right for each."""
        items, new = Workers.has[0], {}
        for symbol, address in those:
            it = items[symbol]
            key = address, it.contents, tuple((o, f, t if t[0] == s.RUNTIME else None) for o, f, t in it.references)
            new.setdefault(key, []).append(symbol)
        more = [key for key in new if key not in self.known]
        more.sort(key=lambda key: -len(key[1]))
        told = self.pool.imap(Workers.one, [(new[key][0], key[0]) for key in more], max(1, min(16, len(more) // 100)))
        self.known.update(zip(more, told))
        return [(symbol, self.known[key]) for key, symbols in new.items() for symbol in symbols]


def read(folder):
    """All that the crates' objects define."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(folder)))
    paths = [p for it in "core os access global alloc heap std".split() for p in glob.glob(f"{here}/out/library-opt/{it}-*.rto")]
    paths += [f"{folder}/{it}.rto" for it in "yeoul tarae_ring tarae_vt tarae battle battle_main".split()]
    return {it.symbol: it for path in paths for it in s.read(path)[1]}


def compare(folder):
    items = read(folder)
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
    size, workers, wrong = 0, Workers(items, made), []
    those = {}  # what was found of each function

    def follow():
        waiting = []
        while pending or waiting:
            if not pending:
                for symbol, found in workers.look([(symbol, places[symbol]) for symbol in waiting]):
                    if isinstance(found, str):
                        if not SAYS_ALL:
                            raise AssertionError(found)
                        wrong.append(found)
                        continue
                    those[symbol] = found
                    for (_, _, target), to in zip(items[symbol].references, found.leads_to):
                        if to is not None:
                            meet(target, to)
                waiting = []
                continue
            follow_one(pending.pop(), waiting)

    def follow_one(symbol, waiting):
        nonlocal size
        for _ in (0,):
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
                waiting.append(symbol)
                size += len(it.contents)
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
    for symbol in [symbol for symbol in those if symbol not in places]:
        del those[symbol]  # it was only tried
    workers.pool.terminate()
    for why in wrong:
        print(why)
    assert not wrong, f"{len(wrong)} functions differ"
    taken = {places[target] for symbol in places if symbol in items for _, field, target in items[symbol].references
             if target in places and (field != s.BRANCH or symbol[0] == s.RECIPE)
             and (target in adapters or target[0] in (s.FUNCTION, s.THUNK, s.RUNTIME, "C"))}  # the others are data
    by_c = {places[(s.FUNCTION, it.function)] for it in crossings
            if it.role in (s.ENTRY, s.ENDS_THREAD) and (s.FUNCTION, it.function) in places}
    addresses = {it.address for it in those.values()}
    for to in {to for it in those.values() for to, _ in it.leads if to is not None} - addresses:
        assert is_clean(made, to), f"{made.names.get(to)} reads what a call leaves open"
    print(room(those.values(), taken, by_c | {main}, {places[it] for it in s.NO_STACK if it in places}))
    print(f"{len(places)} items, {size} bytes before they were joined: each is where its references lead")


def spoilt(what):
    """What check_function says once one bit of one instruction of the function is another. That a reference leads elsewhere now
    is what `compare` sees, as each symbol has one place."""
    symbol, address, number, bit = what
    items, made = Workers.has
    was, leads_to = made.words, check_function(items, made, items[symbol], address).leads_to
    made.words, made.last = list(was), (None, ())
    made.words[number] ^= 1 << bit
    try:
        now = check_function(items, made, items[symbol], address).leads_to
        return what, None if now == leads_to else "it leads elsewhere"
    except AssertionError as why:
        return what, str(why)
    except Exception as why:  # it goes to where there is nothing
        return what, repr(why)
    finally:
        made.words, made.last = was, (None, ())


def known_functions(items, made):
    """Those whose name says where they are, with where they begin and end."""
    start, size = made.sections[0][:2]
    names = collections.Counter(it.name for it in items.values() if it.kind == s.CODE and it.symbol[0] == s.FUNCTION)
    known = []
    for it in items.values():
        its = [a for a in made.named.get(it.name, ()) if start <= a < start + size]
        if it.kind == s.CODE and it.symbol[0] == s.FUNCTION and it.contents and names[it.name] == 1 and its:
            known.append((it.symbol, min(its), made.after(min(its))))
    return known


def spoil(folder, count):
    """Changes single bits in the functions that the link wrote, and in the parts that they go to, and says which of the
    changes nothing sees."""
    items, made = read(folder), Object(f"{folder}/linked.o")
    known, start = known_functions(items, made), made.text
    random.seed(int(os.environ.get("SEED") or 1))
    workers, tries = Workers(items, made), []
    those = random.choices(known, [end - address for _, address, end in known], k=count)
    good = dict(workers.look({(symbol, address) for symbol, address, _ in those}))
    for symbol, address, end in those:
        if not isinstance(good[symbol], str):
            at = random.randrange(address, end, 4)
            if made.word(at) >> 26 & 31 == 5 and made.is_part(part := made.goes(at, made.word(at))):
                at = random.randrange(part, made.after(part), 4)
            tries.append((symbol, address, (at - start) // 4, random.randrange(32)))
    seen, unseen = collections.Counter(), []
    for (symbol, _, number, bit), why in workers.pool.imap_unordered(spoilt, tries, 8):
        if why is None:
            unseen.append((items[symbol].name.decode(), number, bit))
        seen[why is not None] += 1
    workers.pool.terminate()
    for name, number, bit in sorted(unseen):
        word = made.words[number]
        print(f"not seen: {name} at {start + 4 * number:#x}: {word:#010x} became {word ^ 1 << bit:#010x}")
    print(f"{len(tries)} changes of one bit, {seen[True]} seen")


def ran(symbol):
    """What runs.py finds of a function, if same.py takes it for the same."""
    items, made = Workers.has
    it, address = items[symbol[0]], symbol[1]
    try:
        found = check_function(items, made, it, address)
    except AssertionError:
        return None
    leads = {target: to for (_, _, target), to in zip(it.references, found.leads_to) if to is not None}
    for seed in range(4):
        try:
            differs = runs.differ(it.contents, it.references, made, address, leads, seed)
        except same.Differs as why:
            differs = why
        if differs:
            return f"{it.name.decode()} at {address:#x}, run {seed}: {str(differs)[:300]}"
    return ""


def run_some(folder, count):
    """Runs functions before and after with made-up numbers: see runs.py."""
    items, made = read(folder), Object(f"{folder}/linked.o")
    random.seed(int(os.environ.get("SEED") or 1))
    known = known_functions(items, made)
    workers = Workers(items, made)
    told = workers.pool.map(ran, [it[:2] for it in random.sample(known, min(count, len(known)))], 16)
    workers.pool.terminate()
    odd = [it for it in told if it]
    print("\n".join(odd[:20]))
    assert not odd, f"{len(odd)} functions do something else in a run"
    print(f"{len(told)} functions of {len(known)} did the same in 4 runs each, {told.count(None)} of them not looked at")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "spoil":
        spoil(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2000)
    elif len(sys.argv) > 2 and sys.argv[1] == "run":
        run_some(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2000)
    elif len(sys.argv) > 1:
        compare(sys.argv[1])
    else:
        for test in (unused_goes, same_becomes_one, identity_stays, calls_lead_there, copies_wait, one_adapter, constants_pack,
                     free_words_go, ends_are_shared, runtime_is_near, tables_stay,
                     few_become_one, unknown_stays, same_sees, less_is_done, looks_go, rows_are_shared, room_is_kept,
                     another_compiler, written_as_read):
            test()
            print("ok ", test.__name__)
