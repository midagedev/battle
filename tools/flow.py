"""What tools/shrink.py leaves out of a function because of what goes on around it, block by block. Three things:
  - `lessened`: values that a register has already, instructions whose result nobody reads, comparisons that a jump can do by
    itself, and the same end of several blocks.
  - `unchecked`: looks at whether the stack has room, where a function that called this one has looked for both.
  - `outlined`: instructions in a row that are there several times become one function, in the modules where time matters less.

None of this has to be trusted: shrink.py asks same.py about each function that comes out of here, and keeps what it had if the
answer isn't yes. `unchecked` does have a rule of its own, and test_shrink.py goes over the calls of the whole program for it.

A function is a dictionary of blocks, as shrink.blocks makes it: the instructions with what they refer to, and how it ends.
Registers are bits: 0-30 are x0-x30, 31 is sp and 32 the flags."""
import array
import collections

import same
import shrink as s

FLAGS, SP, LINK = 1 << 32, 1 << 31, 1 << 30
ALL = (1 << 33) - 1
SCRATCH = sum(1 << r for r in range(9, 18)) | FLAGS  # nobody reads these after a call, or as a function begins
CALL = ALL & ~SCRATCH, ALL & ~(sum(1 << r for r in range(19, 30)) | SP)  # what one may read, and what it may change
NONE, LOAD, STORE, OTHER = range(4)  # what an instruction does with memory


def bit(r):
    """For a field where 31 is zero and not sp."""
    return 0 if r == 31 else 1 << r


def learn(word):
    """What an instruction reads and changes, where in it a register stands that another one could take the place of, and what
    it does with memory. None if it isn't known."""
    it = same.MEANING(word)
    if it is None or it[0] in (same.JUMP, same.WHEN, same.ZERO, same.BIT, same.PAGE):
        return None
    kind = it[0]
    if kind in (same.CALL, same.REGISTER):
        if kind == same.REGISTER and it[1] == 0:
            return 1 << it[2], 0, (), NONE
        return CALL[0] | (1 << it[2] if kind == same.REGISTER else 0), SCRATCH if word == s.RETURN else CALL[1], (), OTHER
    if kind in (same.TRAP, same.NOTHING):
        return 0, 0, (), OTHER if kind == same.TRAP else NONE
    if kind == same.HERE:
        return 0, 1 << it[1], (), NONE
    if kind == same.ADD:
        _, _, _, says, d, n, m, _, option = it
        by_sp = m is None or option is not None
        reads = (1 << n if by_sp else bit(n)) | (0 if m is None else bit(m))
        changes = bit(d) | FLAGS if says else 1 << d if by_sp else bit(d)
        return reads, changes, places((5, n), (16, m)), NONE
    if kind == same.LOGIC:
        _, _, which, d, n, m, _, _ = it
        changes = bit(d) | FLAGS if which == 3 else 1 << d if m is None else bit(d)
        return bit(n) | (0 if m is None else bit(m)), changes, places((5, n), (16, m)), NONE
    if kind == same.WIDE:
        return bit(it[3]) if it[2] == 3 else 0, bit(it[3]), (), NONE
    if kind == same.FIELD:
        return bit(it[4]) | (bit(it[3]) if it[2] == 1 else 0), bit(it[3]), places((5, it[4])), NONE
    if kind == same.EXTRACT:
        return bit(it[3]) | bit(it[4]), bit(it[2]), places((5, it[3]), (16, it[4])), NONE
    if kind == same.TWO:
        return bit(it[4]) | bit(it[5]), bit(it[3]), places((5, it[4]), (16, it[5])), NONE
    if kind == same.ONE:
        return bit(it[4]), bit(it[3]), places((5, it[4])), NONE
    if kind == same.MULTIPLY:
        return bit(it[4]) | bit(it[5]) | bit(it[6]), bit(it[3]), places((5, it[4]), (16, it[5]), (10, it[6])), NONE
    if kind == same.CARRY:
        return bit(it[5]) | bit(it[6]) | FLAGS, bit(it[4]) | (FLAGS if it[3] else 0), places((5, it[5]), (16, it[6])), NONE
    if kind == same.PICK:
        return bit(it[5]) | bit(it[6]) | FLAGS, bit(it[4]), places((5, it[5]), (16, it[6])), NONE
    if kind == same.COMPARE:
        return bit(it[3]) | (0 if it[5] else bit(it[4])) | FLAGS, FLAGS, places((5, it[3])), NONE
    if kind == same.FLAG:
        return (0 if it[2] is None else bit(it[2])) | FLAGS, FLAGS, (), NONE
    if kind == same.ATOMIC:
        _, _, n, those, into, _ = it
        return sum(map(bit, {*those} - {n})) | (0 if n is None else 1 << n), 0 if into is None else bit(into), (), OTHER
    if kind == same.MEMORY:
        _, _, load, floats, _, those, n, _, index, how = it
        reads, changes = 1 << n, 1 << n if how & 1 else 0
        where = () if how & 1 else places((5, n))
        if index:
            reads |= bit(index[0])
            where += places((16, index[0]))
        if floats:
            return reads, changes, where, LOAD if load else STORE
        for r in those:
            if load:
                changes |= bit(r)
            else:
                reads |= bit(r)
        return reads, changes, where if load or how & 1 else where + places(*zip((0, 10), those)), LOAD if load else STORE
    how, d, n = it[1], it[3], it[4]
    return (bit(n) if how in ("to", "x to v") else 0, bit(d) if how in ("from", "v to x") else FLAGS if how == "v to f" else 0,
            places((5, n)) if how in ("to", "x to v") else (), NONE)


def places(*those):
    return tuple(at for at, r in those if r is not None and r != 31)


LEARNT = {}


def about(word):
    it = LEARNT.get(word, 0)
    if it == 0:
        it = LEARNT[word] = learn(word)
    return it


def effects(words, refers):
    """What the instructions of one entry of a block read and change. One that isn't known reads all."""
    if refers:
        return (0, 1 << (words[1] & 31)) if len(words) == 2 else CALL
    it = about(words[0])
    if it is None:
        return CALL if s.is_jump(words[0]) else (ALL, 0)
    return it[:2]


# --- values that are there already

def constant(word):
    """The number that this puts into its register, or None."""
    it = same.MEANING(word)
    if it[0] == same.WIDE and it[2] != 3:
        return it[4] if it[2] == 2 else ~it[4] & (1 << it[1]) - 1
    if word & 0x7FFFFFE0 in (0x6A1F03E0, 0x2A1F03E0) or word & 0x7FE0FC00 == 0x4A000000 and word >> 5 & 31 == word >> 16 & 31:
        return 0  # ands and orr of zero and zero, and eor of two that are the same


def width_of(word):
    """How many low bits of what this makes can be other than zero."""
    it = same.MEANING(word)
    if it[0] == same.MEMORY and it[2] and not it[3] and not it[4]:
        return 8 * it[1]
    if it[0] == same.FIELD and it[2] == 2 and it[6] >= it[5]:
        return it[6] - it[5] + 1
    if word & 0x7FFF0FE0 == 0x1A9F07E0:  # cset
        return 1
    if it[0] == same.LOGIC and it[2] == 0 and it[5] is None:
        return it[6].bit_length()
    return 32 if it[0] not in (same.ATOMIC, same.VECTOR, same.HERE, same.MEMORY) and it[1] == 32 else 64


# A value is ("n", number), ("at", symbol, 64), or what stands for one, ending with how many bits it may have: what a register
# held at the start of the function or of a block, or what an instruction made.

class Values:
    """What the registers hold, and the places on the stack, counted from sp."""
    __slots__ = "registers", "stack"

    def __init__(self, registers, stack):
        self.registers, self.stack = registers, stack

    def copy(self):
        return Values(dict(self.registers), dict(self.stack))

    def is_as(self, other):
        return self.registers == other.registers and self.stack == other.stack

    def forget(self, value):
        """Another run of an instruction in a loop makes a new value of the same name."""
        for those in (self.registers, self.stack):
            for where in [where for where, held in those.items() if held == value]:
                del those[where]

    def called(self):
        for r in (*range(19), 30):
            self.registers.pop(r, None)
        self.stack.clear()

    def write(self, at, size):
        for there in [there for there in self.stack if there < at + size and there + 8 > at]:
            del self.stack[there]

    def holders(self, value, r):
        """The other registers with this value, but for x16 and x17, which soon have another."""
        return [other for other, held in self.registers.items() if held == value and other not in (r, 16, 17, 30)]


def met(states, at):
    """What holds where ways meet."""
    first, others = states[0], states[1:]

    def is_old(value):
        return value is None or value[0] == "here" and value[1] == at

    registers, stack = {}, {}
    for r in range(31):
        value = first.registers.get(r)
        registers[r] = ("here", at, r, 64) if is_old(value) or any(it.registers.get(r) != value for it in others) else value
    for place, value in first.stack.items():
        if not is_old(value) and all(it.stack.get(place) == value for it in others):
            stack[place] = value
    return Values(registers, stack)


def fits(n):
    return 0 <= n < 1 << 12 or 0 <= n < 1 << 24 and n & 0xFFF == 0


def as_number(n):
    return n << 10 if n < 1 << 12 else 1 << 22 | n >> 12 << 10


def bits_of(value):
    return 64 if value is None else value[1].bit_length() if value[0] == "n" else value[-1]


MOVE = 0xAA0003E0  # mov of the register at 16 to the one at 0


def is_move(word):
    return word & 0xFFE0FFE0 == MOVE


def replaced(v, word):
    """The same with other registers that hold the same, or with a number."""
    _, _, where, memory = about(word)
    for at in where:
        r = word >> at & 31
        value = v.registers.get(r)
        if value is None:
            continue
        if value == ("n", 0) and (memory == STORE and at in (0, 10)
                                  or at == 16 and word >> 24 & 31 in (0x0A, 0x0B) and not word >> 21 & 1):
            word |= 31 << at
        elif value[0] != "n":
            # The lowest, or else one that is kept over calls. Always the same one, so that others are no longer read.
            those = v.holders(value, r)
            lower = [other for other in those if other < r and (r < 19 or other >= 19)]
            word = word & ~(31 << at) | min(lower or [other for other in those if other >= 19 > r], default=r) << at
    d, n, m = word & 31, word >> 5 & 31, word >> 16 & 31
    if word & 0x1F20FC00 == 0x0B000000 and m != 31 and n != 31:  # add and sub of a register as it is
        value, bits, says = v.registers.get(m), 64 if word >> 31 else 32, word >> 29 & 1
        if value and value[0] == "n" and (says or d != 31):
            number, minus = value[1] & (1 << bits) - 1, word >> 30 & 1
            if fits(number) and (number or minus or not says):
                word = word & 0xE0000000 | 0x11000000 | as_number(number) | n << 5 | d
            elif number and fits((1 << bits) - number):  # the opposite carries and overflows alike, but for 0
                word = word & 0xE0000000 ^ 1 << 30 | 0x11000000 | as_number((1 << bits) - number) | n << 5 | d
    if word & 0xFFFF0000 == 0xD3400000 and n != 31 and bits_of(v.registers.get(n)) <= (word >> 10 & 63) + 1:
        word = MOVE | n << 16 | d  # it cuts off what is zero
    elif word & 0xFFE0FFE0 == 0x2A0003E0 and m != 31 and bits_of(v.registers.get(m)) <= 32:
        word = MOVE | m << 16 | d
    if word & 0xFFFFFC00 == 0x9E670000 and v.registers.get(n) == ("n", 0):
        word = 0x2F00E400 | d  # movi d, #0
    return word


def on_stack(word):
    """For a load or store of whole registers at a place counted from sp: the places with their registers."""
    it = same.MEANING(word)
    if it[0] == same.MEMORY and it[1] == 8 and not it[3] and it[6] == 31 and it[9] == 2 and not it[8]:
        return [(it[7] + 8 * n, r) for n, r in enumerate(it[5])]


def step(v, words, refers, where, may_change):
    """Goes over one entry of a block. Gives what to put in its place, or None for nothing."""
    registers = v.registers
    if refers:
        if len(words) == 2:
            value, d = ("at", refers[1], 64), words[1] & 31
            if may_change and registers.get(d) == value:
                return None
            registers[d] = value
        else:
            v.called()
        return words
    word = words[0]
    if about(word) is None:
        registers.clear()
        v.stack.clear()
        return words
    if may_change:
        word = replaced(v, word)
        if is_move(word) and word >> 16 & 31 == word & 31:
            return None
    _, changes, _, memory = about(word)
    d, m = word & 31, word >> 16 & 31
    number = constant(word)
    if may_change and number == 0 and not changes & FLAGS and d != 31:
        word = 0xD2800000 | d  # it reads no register
    slots = on_stack(word) if memory in (LOAD, STORE) else None
    value = None
    if d != 31:
        if number is not None:
            value = "n", number
        elif is_move(word) and m != 31 or word & 0xFFE0FC00 == 0xEA000000 and word >> 5 & 31 == m != 31:  # mov, and ands x, y, y
            value = registers.get(m)
    if slots and memory == LOAD and len(slots) == 1 and d != 31:
        value = v.stack.get(slots[0][0])
        if may_change and value is not None and registers.get(d) != value:
            r = min(v.holders(value, d), default=None)
            if r is not None:
                word, slots, memory = MOVE | r << 16 | d, None, NONE
            elif value[0] == "n" and value[1] < 1 << 16:
                word, slots, memory = 0xD2800000 | value[1] << 5 | d, None, NONE
    if may_change and value is not None and not changes & FLAGS and registers.get(d) == value:
        return None
    if same.MEANING(word)[0] in (same.CALL, same.REGISTER):
        v.called()
        return (word,)
    if memory == OTHER or memory == STORE and not slots:
        it = same.MEANING(word)
        if memory == STORE and it[6] == 31 and it[9] == 2 and not it[8]:
            v.write(it[7], it[1] * len(it[5]))
        else:
            v.stack.clear()
    elif memory == STORE:
        for at, r in slots:
            v.write(at, 8)
            held = ("n", 0) if r == 31 else registers.get(r)
            if held is not None:
                v.stack[at] = held
    if changes & SP:
        v.stack.clear()
    for r in range(31):
        if changes >> r & 1:
            if value is not None and r == d:
                registers[r] = value
            else:
                fresh = "made", where, r, width_of(word) if r == d else 64
                v.forget(fresh)
                registers[r] = fresh
    if slots and memory == LOAD:
        for at, r in slots:
            if r != 31:
                v.stack[at] = registers[r]
    return (word,)


def leads_from(known):
    comes = {at: [] for at in known}
    for at, (_, end) in known.items():
        for to in s.leads(end):
            comes[to].append(at)
    return comes


def fixed(end):
    """How many entries at the end of a block belong to how it ends."""
    return 3 if end[0] == s.CHOOSES else 1 if end[0] == s.ENDS else 0


def reuse(known, first):
    """Leaves out what puts a value where it is, and reads each from where that lets others go."""
    comes, begins, ends = leads_from(known), {}, {}
    entry = Values({r: ("start", r, 64) for r in range(31)}, {})
    order, seen, pending = [], set(), [first]
    while pending:
        at = pending.pop()
        if at not in seen:
            seen.add(at)
            order.append(at)
            pending.extend(reversed(s.leads(known[at][1])))
    pending, waits, rounds = order[::-1], set(order), 0
    while pending:
        at = pending.pop()
        waits.discard(at)
        rounds += 1
        if rounds > 40 * len(order) + 200:
            return
        states = [ends[it] for it in comes[at] if it in ends] + ([entry] if at == first else [])
        v = states[0].copy() if len(states) == 1 and len(comes[at]) < 2 else met(states, at)
        if at in begins and begins[at].is_as(v):
            continue
        begins[at] = v.copy()
        for number, (words, refers) in enumerate(known[at][0]):
            step(v, words, refers, (at, number), False)
        if at not in ends or not ends[at].is_as(v):
            ends[at] = v
            for to in s.leads(known[at][1]):
                if to not in waits:
                    waits.add(to)
                    pending.append(to)
    for at in order:
        v, (body, end), out = begins[at], known[at], []
        for number, (words, refers) in enumerate(body):
            now = step(v, words, refers, (at, number), number < len(body) - fixed(end))
            if now is not None:
                out.append((now, refers))
        known[at] = out, end


# --- what nobody reads

def read_later(known):
    """For each block, the registers whose values something after it reads."""
    comes, after, start, pending = leads_from(known), dict.fromkeys(known, 0), dict.fromkeys(known, 0), list(known)
    does = {}
    for at, (body, _) in known.items():
        reads, changes = 0, 0
        for words, refers in reversed(body):
            its, those = effects(words, refers)
            reads, changes = reads & ~those | its, changes | those
        does[at] = reads, changes
    while pending:
        at = pending.pop()
        end, reads = known[at][1], 0
        for to in s.leads(end):
            reads |= start[to]
        if end[0] == s.SPLITS:
            reads |= FLAGS if end[1] < 16 else 1 << (end[1] & 31)
        elif end[0] == s.LEAVES:
            reads |= FLAGS
        after[at] = reads
        reads = reads & ~does[at][1] | does[at][0]
        if reads != start[at]:
            start[at] = reads
            pending.extend(comes[at])
    return after, start


def is_free(words, refers):
    """Whether an entry does nothing but to change registers. A load is only free if it is from the function's own stack."""
    if refers:
        return len(words) == 2
    it = about(words[0])
    if it is None or it[1] & SP or it[3] not in (NONE, LOAD) or not it[1]:
        return False
    if it[3] == LOAD:
        its = same.MEANING(words[0])
        return its[6] == 31 and its[9] == 2 and not its[3]
    return same.MEANING(words[0])[0] != same.VECTOR


def drop(known):
    """Leaves out what makes something that nobody reads."""
    after, _ = read_later(known)
    is_less = False
    for at, (body, end) in known.items():
        live, out = after[at], []
        for words, refers in reversed(body):
            reads, changes = effects(words, refers)
            if is_free(words, refers):
                if not changes & live:
                    is_less = True
                    continue
                if changes & FLAGS and not live & FLAGS:
                    word = words[0]
                    if constant(word) == 0:
                        words = (0xD2800000 | word & 31,)
                    elif word & 0xFFE0FC00 == 0xEA000000 and word >> 5 & 31 == word >> 16 & 31:  # ands x, y, y
                        words = (MOVE | word & 0x1F001F,)
                    reads, changes = effects(words, refers)
            live = live & ~changes | reads
            out.append((words, refers))
        known[at] = out[::-1], end
    return is_less


# --- comparisons that a jump does by itself

def looks_at(word):
    """The register that this only compares with zero: tst x, x and cmp x, #0."""
    n = word >> 5 & 31
    if n != 31 and (word & 0x7FE0FC1F == 0x6A00001F and n == word >> 16 & 31 or word & 0x7FFFFC1F == 0x7100001F):
        return n


def direct(known):
    """Jumps by a register in place of the flags, where those are of no use after it: cbz, cbnz, tbz and tbnz."""
    _, start = read_later(known)
    for at, (body, end) in known.items():
        if end[0] != s.SPLITS or end[1] >= 16 or not body or body[-1][1] or any(start[to] & FLAGS for to in end[2:]):
            continue
        (word,), when = body[-1][0], end[1]
        r = looks_at(word)
        if r is None:
            continue
        if when < 2 and len(body) > 1 and not body[-2][1]:
            sets = body[-2][0][0]
            if sets & 0x7FFF0FE0 == 0x1A9F07E0 and sets & 31 == r:  # cset, and then a look at that: by its condition
                known[at] = body[:-1], (s.SPLITS, sets >> 12 & 15 ^ when, *end[2:])
                continue
        top = 63 if word >> 31 else 31
        if when < 2:
            it = word >> 31 << 31 | 0x34000000 | when << 24
        elif when in (4, 5, 10, 11):  # mi and pl, and ge and lt, which are the same of something and zero
            it = 0x36000000 | top >> 5 << 31 | (top & 31) << 19 | (when in (4, 11)) << 24
        else:
            continue
        known[at] = body[:-1], (s.SPLITS, it | r, *end[2:])


def share_ways(known):
    """Where blocks that go on in the same way end with the same instructions, those stay in one place."""
    fresh, is_less = max(known) + 1, True
    while is_less:
        is_less, alike = False, {}
        for at, (body, end) in known.items():
            least = 2 if end[0] == s.GOES else 1
            if end[0] in (s.GOES, s.SPLITS) and len(body) >= least:
                alike.setdefault((end, tuple(body[-least:])), []).append(at)
        for (end, least), those in alike.items():
            if len(those) < 2 or any(known[at][1] != end for at in those):
                continue
            bodies, size = [known[at][0] for at in those], len(least)
            while all(len(it) > size and it[-size - 1] == bodies[0][-size - 1] for it in bodies):
                size += 1
            known[fresh] = bodies[0][-size:], end
            for at in those:
                known[at] = known[at][0][:-size], (s.GOES, fresh)
            fresh += 1
            is_less = True


def lessened(known, first):
    def size():
        return sum(len(body) for body, _ in known.values())

    for _ in range(4):
        was = size()
        reuse(known, first)
        direct(known)
        while drop(known):
            pass
        known, first = s.joined(known, first)
        if size() == was:
            break
    share_ways(known)
    return s.joined(known, first)


# --- whether the stack has room

LOOKS = ((0xEB1B00DF,), None), ((0xEB3B60DF,), None)  # cmp x6, x27
DEEPEST = 3072  # bytes that functions which don't look may go below one that does: UNCHECKED_SIZE of the compiler
SMALL = 512  # and those of them that can be called by an address
UNKNOWN = 1 << 40


def depth_of(known, first):
    """How far sp goes down in a function, and how much it asks for at the start, or None if it doesn't. If that isn't of the
    known form, the depth is UNKNOWN."""
    body, end = known[first]
    asks = None
    if end[0] == s.LEAVES:
        if len(body) < 2 or end[1] != 11 or body[-1] not in LOOKS or body[-2][0][0] & 0xFF8003FF != 0xD10003E6:
            return UNKNOWN, UNKNOWN  # not sub x6, sp, #n; cmp x6, x27; b.lt
        word = body[-2][0][0]
        asks = (word >> 10 & 0xFFF) << (12 if word >> 22 & 1 else 0)
    deep = 0
    for body, _ in known.values():
        for words, refers in body:
            it = None if refers else same.MEANING(words[0])
            if not it:
                continue
            if it[0] == same.ADD and it[4] == 31 and it[6] is None and not it[3]:
                if it[2]:
                    deep += it[7]
            elif it[0] == same.MEMORY and it[6] == 31 and it[9] & 1:
                deep += max(0, -it[7])
            elif about(words[0]) and about(words[0])[1] & SP:
                return UNKNOWN, asks
    return deep, asks


def unchecked(functions, taken, apart, may_call):
    """Takes the look at whether the stack has room out of functions, and gives those. A function without one relies on the
    last that looked before it. So all that can be called from there without another look may go DEEPEST below that at most,
    and there has to be one look in each circle of calls. The compiler lets those that call nothing use as much without one. `functions` has the blocks and the first one for each symbol. Those in
    `taken` can be called from anywhere by an address, and those in `apart` by C, so they still look. So do those that call what
    is neither here nor in `may_call`, which are functions in C: each of those has the room that it had."""
    calls = {}
    for symbol, (known, first) in functions.items():
        calls[symbol] = {refers[1] if refers else None for body, _ in known.values() for words, refers in body
                         if (len(words) == 1 if refers else same.MEANING(words[0]) and same.MEANING(words[0])[:2] == (same.REGISTER, 1))}
    circles, order = in_order(calls)
    owns = {symbol: depth_of(*functions[symbol]) for symbol in order}
    # What one that never looked goes on to is as good as called by an address too, if that one is.
    taken, more = set(taken), list(taken)
    while more:
        symbol = more.pop()
        if symbol in functions and owns[symbol][1] is None:
            more += calls[symbol] - taken - {None}
            taken |= calls[symbol] - {None}
    # What a call by an address may lead to takes this much. It is true if all that can be called so take no more, given that.
    by_address, most = 0, SMALL
    while most > by_address:
        by_address, most, deep, less = most, 0, {}, set()
        if by_address > DEEPEST:
            return set()
        for symbol in order:
            own, asks = owns[symbol]
            whole = own + max([by_address if it is None else deep.get(it, 0) if it in functions else 0 if it in may_call else UNKNOWN
                               for it in calls[symbol]], default=0)
            if asks is None or symbol not in circles and symbol not in apart and whole <= (SMALL if symbol in taken else DEEPEST):
                deep[symbol] = whole
                if asks is not None:
                    less.add(symbol)
                if symbol in taken:
                    most = max(most, whole)
    for symbol in less:
        known, first = functions[symbol]
        body, end = known[first]
        known[first] = body[:-2], (s.GOES, end[3])
    return less


def in_order(calls):
    """Those that call each other in a circle, and all of them, each after what it calls."""
    number, low, open_, path, order, circles = {}, {}, set(), [], [], set()
    for root in calls:
        if root in number:
            continue
        pending = [(root, None)]
        while pending:
            at, those = pending.pop()
            if those is None:
                number[at] = low[at] = len(number)
                path.append(at)
                open_.add(at)
                those = iter([it for it in calls[at] if it in calls])
            for it in those:
                if it not in number:
                    pending += (at, those), (it, None)  # and then on with those
                    break
                if it in open_:
                    low[at] = min(low[at], low[it])
            else:
                if low[at] == number[at]:
                    part = [path.pop()]
                    while part[-1] != at:
                        part.append(path.pop())
                    open_.difference_update(part)
                    order += part
                    if len(part) > 1 or at in calls[at]:
                        circles.update(part)
                if pending:
                    low[pending[-1][0]] = min(low[pending[-1][0]], low[at])
    return circles, order


# --- instructions in a row that are there several times

LONGEST = 48  # instructions of one piece
PUSH, POP = 0xA9BF7BFD, 0xA8C17BFD  # stp x29, x30, [sp, #-16]! and ldp x29, x30, [sp], #16
NEVER, INSIDE, CALLS, TO_THE_END, LAST = range(5)  # where in a piece an instruction may be: a call only as the last one


def link_is_saved(known, first):
    """For each block, whether the way back lies on the stack as it begins, so that a call does no harm to it."""
    saved, pending = {first: False}, [first]
    while pending:
        at = pending.pop()
        now = saved[at]
        for words, refers in known[at][0]:
            if not refers and words[0] == PUSH:
                now = True
            elif not refers and (words[0] == POP or (about(words[0]) or (0, ALL))[1] & LINK and not is_call(words[0])):
                now = False
        for to in s.leads(known[at][1]):
            if to not in saved or saved[to] and not now:
                saved[to] = now
                pending.append(to)
    return saved


def is_call(word):
    return word >> 26 == 0x25 or word & 0xFFFFFC1F == 0xD63F0000


def role(words, refers, is_saved, end, is_last):
    """Where in a piece this may be, in a block that ends so."""
    word = words[0]
    is_end = end[0] == s.ENDS
    if is_end and is_last:
        return LAST if word == s.RETURN or refers and s.is_jump(word) else NEVER
    if refers:
        it = INSIDE if len(words) == 2 else CALLS if is_call(word) else NEVER
    elif is_call(word):
        it = CALLS
    elif about(word) is None or word in (PUSH, 0x910003FD):  # and mov x29, sp
        return NEVER
    elif word == POP or about(word)[1] & SP:
        return TO_THE_END if is_end else NEVER
    else:
        it = NEVER if (about(word)[0] | about(word)[1]) & LINK else INSIDE
    if not is_saved and it in (INSIDE, CALLS):
        return TO_THE_END if is_end else NEVER  # a jump there leaves the way back as it is
    return it


def outlined(functions, is_cold, least, name):
    """Puts calls of new functions, or jumps to them, in place of what is there several times in the cold ones, if that saves
    `least` instructions or more. Gives the new functions: symbols, which `name` makes of a number, with the instructions and
    their references. The longest go first."""
    ids, entries, tokens, roles, where = {}, [], [], [], []
    for symbol, (known, first) in functions.items():
        if not is_cold(symbol):
            continue
        saved = link_is_saved(known, first)
        for at, (body, end) in known.items():
            is_saved, stop = saved.get(at, False), len(body) - (3 if end[0] == s.CHOOSES else 0)
            for number, entry in enumerate(body):
                words, refers = entry
                if words[0] in (PUSH, POP) and not refers:
                    is_saved = words[0] == PUSH
                it = ids.get(entry)
                if it is None:
                    it = ids[entry] = len(entries)
                    entries.append(entry)
                tokens.append(it)
                roles.append(role(words, refers, is_saved, end, number == len(body) - 1) if number < stop else NEVER)
                where.append((symbol, at, number))
            tokens.append(-1)
            roles.append(NEVER)
            where.append(None)
    levels = repeated(tokens, roles)
    used, pieces, sites = bytearray(len(tokens) + LONGEST), [], {}
    while levels:
        length, groups = levels.pop()
        for group in groups:
            free, last = [], -1
            for at in group:
                if at >= last and not any(used[at:at + length]):
                    free.append(at)
                    last = at + length
            if len(free) < 2:
                continue
            at = free[0]
            ends_by = roles[at + length - 1]
            size = sum(len(entries[it][0]) for it in tokens[at:at + length])
            if len(free) * (size - 1) - size - (ends_by not in (CALLS, LAST)) < least:
                continue
            for at in free:
                used[at:at + length] = b"\1" * length
                sites.setdefault(where[at][:2], []).append((where[at][2], length, len(pieces), ends_by == LAST))
            pieces.append(([entries[it] for it in tokens[at:at + length]], ends_by))
    symbols = [name(number) for number in range(len(pieces))]
    for (symbol, at), those in sites.items():
        known, _ = functions[symbol]
        body, end = known[at]
        body = list(body)
        for number, length, piece, is_jump in sorted(those, reverse=True):
            body[number:number + length] = [((s.JUMP if is_jump else 0x94000000,), (s.BRANCH, symbols[piece]))]
        known[at] = body, end
    made = {}
    for symbol, (body, ends_by) in zip(symbols, pieces):
        words, references = [], []
        for its, refers in body:
            if refers:
                references.append((4 * len(words), *refers))
            words.extend(its)
        if ends_by == CALLS:  # what it calls goes back to where this was called from
            words[-1] = s.JUMP if words[-1] >> 26 == 0x25 else 0xD61F0000 | words[-1] & 0x3E0
        elif ends_by != LAST:
            words.append(s.RETURN)
        made[symbol] = words, references
    return made


def repeated(tokens, roles):
    """For each length, the groups of places where the same is, if it could be a piece. The same of one more is the same of one
    less, and then the same one."""
    until, count = [0], 0  # how many before each place are for a piece that goes on to the end
    for it in roles:
        count += it == TO_THE_END
        until.append(count)
    levels, parts = [], collections.defaultdict(list)
    for at, (token, it) in enumerate(zip(tokens, roles)):
        if it != NEVER:
            parts[token].append(at)
    for length in range(1, LONGEST + 1):
        groups = [array.array("i", part) for part in parts.values() if len(part) > 1]
        if not groups:
            break
        fit, parts = [], {}
        for number, those in enumerate(groups):
            if length > 1:
                # The same instructions can have other roles elsewhere, where the way back isn't on the stack.
                part = those if roles[those[0] + length - 1] == LAST else [at for at in those if until[at] == until[at + length]]
                if len(part) > 1:
                    fit.append(part)
            for at in those:
                if roles[at + length - 1] in (INSIDE, TO_THE_END) and roles[at + length] != NEVER:
                    parts.setdefault((number, tokens[at + length]), []).append(at)
        levels.append((length, fit))
    return levels
