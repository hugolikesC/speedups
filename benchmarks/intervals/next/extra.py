"""Transfer-only families. Opaque signed ledgers and state-dependent affine actions."""
from functools import partial
from itertools import accumulate, repeat
from operator import itemgetter
from random import Random

from guard import Box

FAMILIES = ("ledger", "affine")
SEEDS = (626311, 943991)
ZERO = (0, 0, None)
MOD = 1000003
UNIT = (1, 0)


def combine(u, v):
    # The minimum includes the level immediately before the first change.
    net, low, earliest = u
    if net + v[1] < low:
        low, earliest = net + v[1], v[2]
    return net + v[0], low, earliest


def report(value):
    net, low, first = value
    return net, -low, first


def scan_ledger(piece, offset, state):
    net = low = 0
    first = None
    for i, atom in enumerate(piece, offset):
        net += atom.value
        if net < low:
            low, first = net, i
    return state, Box((net, low, first))


def join_ledger(a, b):
    return Box(combine(a.value, b.value))


class Ledger:
    def __init__(self, make, spec):
        self.obj = make(tuple(map(Box, spec)), scan_ledger, join_ledger, Box(ZERO), width=64)

    def apply(self, request):
        edits, spans = request
        if edits:
            self.obj.replace(tuple((i, Box(v)) for i, v in edits))
        return tuple(report(self.obj.query(a, b)[1].value) for a, b in spans)


def balances(data, a, b):
    net = low = 0
    first = None
    for i in range(a, b):
        net += data[i]
        if net < low:
            low, first = net, i
    return net, low, first


class LedgerDirect:
    def __init__(self, spec):
        self.data = list(spec)

    def change(self, edits):
        for i, value in edits:
            self.data[i] = value

    def query(self, lo, hi):
        return balances(self.data, lo, hi)

    def apply(self, request):
        edits, spans = request
        if edits:
            self.change(edits)
        return tuple(report(self.query(a, b)) for a, b in spans)


class Prefix(LedgerDirect):
    def __init__(self, spec):
        super().__init__(spec)
        self.prefix = None

    def change(self, edits):
        super().change(edits)
        self.prefix = None

    def query(self, lo, hi):
        if self.prefix is None:
            self.prefix = list(accumulate(self.data, initial=0))
        sums = self.prefix
        part = sums[lo:hi+1]
        low = min(part)
        first = lo - 1 + part.index(low) if low < sums[lo] else None
        return sums[hi] - sums[lo], low - sums[lo], first


class Blocks(LedgerDirect):
    """Maintain a flat array of raw summaries in 64-entry blocks."""
    def __init__(self, spec):
        super().__init__(spec)
        self.blocks = [balances(spec, i, min(i+64, len(spec))) for i in range(0, len(spec), 64)]

    def change(self, edits):
        super().change(edits)
        for j in {i//64 for i, _ in edits}:
            self.blocks[j] = balances(self.data, 64*j, min(len(self.data), 64*j+64))

    def query(self, lo, hi):
        if hi - lo <= 128:
            return balances(self.data, lo, hi)
        left, end = (lo+63)//64, hi//64
        value = balances(self.data, lo, left*64)
        for j in range(left, end):
            value = combine(value, self.blocks[j])
        return combine(value, balances(self.data, end*64, hi))


def compose(left, right):
    a, b = left
    c, d = right
    return c*a % MOD, (c*b+d) % MOD


def scan_affine(piece, offset, state):
    a, b = UNIT
    for j, row in enumerate(piece, offset):
        state, m, c = row[state]
        a, b = m*a % MOD, (m*b+c+j) % MOD
    return state, (a, b)


class Affine:
    def __init__(self, make, spec):
        self.obj = make(spec, scan_affine, compose, UNIT, states=len(spec[0]), width=16)

    def apply(self, request):
        edits, state, x, commands = request
        if edits:
            self.obj.replace(edits)
        replies = []
        for kind, j, n in commands:
            if kind == 0:
                state, (a, b) = self.obj.repeat(j, n, state)
            else:
                state, (a, b) = self.obj.query(j, j+n, state)
            x = (a*x + b) % MOD
            replies.append((state, x))
        return tuple(replies)


class AffineDirect:
    def __init__(self, spec):
        self.data = list(spec)

    def change(self, j, row):
        self.data[j] = row

    def run(self, state, x, j, n):
        row = self.data[j]
        for _ in range(n):
            state, a, b = row[state]
            x = (a*x + b + j) % MOD
        return state, x

    def apply(self, request):
        edits, state, x, commands = request
        for j, row in edits:
            self.change(j, row)
        replies = []
        for kind, j, n in commands:
            if kind == 0:
                state, x = self.run(state, x, j, n)
            else:
                for index in range(j, j+n):
                    state, a, b = self.data[index][state]
                    x = (a*x + b + index) % MOD
            replies.append((state, x))
        return tuple(replies)


class Doubling(AffineDirect):
    """Build powers for all incoming states of an item as higher levels are requested."""
    def __init__(self, spec):
        super().__init__(spec)
        self.cache = [[] for _ in spec]

    def change(self, j, row):
        super().change(j, row)
        self.cache[j].clear()

    def run(self, state, x, j, n):
        if n <= 3:
            return super().run(state, x, j, n)
        levels = self.cache[j]
        if not levels:
            levels.append(tuple((s, a, b+j) for s, a, b in self.data[j]))
        while len(levels) < n.bit_length():
            prev = levels[-1]
            new = []
            for s, a, b in prev:
                end, c, d = prev[s]
                new.append((end, c*a % MOD, (c*b+d) % MOD))
            levels.append(new)
        while n:
            i = n.bit_length() - 1
            state, a, b = levels[i][state]
            x = (a*x+b) % MOD
            n -= 1 << i
        return state, x


class Cycles(AffineDirect):
    """Cache a transient, one state cycle, and all their prefix actions."""
    def __init__(self, spec):
        super().__init__(spec)
        self.paths = [{} for _ in spec]

    def change(self, j, row):
        super().change(j, row)
        self.paths[j].clear()

    def run(self, state, x, j, n):
        if n <= 10:
            return super().run(state, x, j, n)
        cache = self.paths[j]
        hit = cache.get(state)
        if hit is None:
            offsets, walk = {}, []
            s = state
            while s not in offsets:
                offsets[s] = len(walk)
                walk.append(s)
                s = self.data[j][s][0]
            start = offsets[s]

            def prefixes(first, last):
                parts = [(walk[first], 1, 0)]
                a, b = 1, 0
                for source in walk[first:last]:
                    dest, c, d = self.data[j][source]
                    a, b = c*a % MOD, (c*b + d+j) % MOD
                    parts.append((dest, a, b))
                return parts

            hit = cache[state] = prefixes(0, start), prefixes(start, len(walk))
        prefix, cycle = hit
        if n < len(prefix):
            s, a, b = prefix[n]
            return s, (a*x + b) % MOD
        _, a, b = prefix[-1]
        x = (a*x + b) % MOD
        q, rem = divmod(n - len(prefix) + 1, len(cycle)-1)
        _, a, b = cycle[-1]
        while q:
            if q & 1:
                x = (a*x + b) % MOD
            q >>= 1
            if q:
                a, b = a*a % MOD, (a*b+b) % MOD
        s, a, b = cycle[rem]
        return s, (a*x+b) % MOD


def methods(group, base, selected):
    direct, basic, family, adapter = {
        "ledger": (LedgerDirect, Prefix, Blocks, Ledger),
        "affine": (AffineDirect, Cycles, Doubling, Affine)
    }[group]
    return dict(Direct=direct, Basic=basic, Family=family, Generic=partial(adapter, base),
                Selected=partial(adapter, selected))


def oracle(group, sample):
    spec, requests = sample
    items = list(spec)
    answers = []
    for request in requests:
        for j, value in request[0]:
            items[j] = value
        reply = []
        if group == "ledger":
            for start, stop in request[1]:
                sums = list(accumulate(items[start:stop], initial=0))
                idx, bottom = min(enumerate(sums), key=itemgetter(1))
                reply.append((sums[-1], -bottom, start + idx - 1 if idx else None))
        else:
            _, state, initial, commands = request
            scale, shift = 1, 0
            for kind, index, n in commands:
                for pos in (repeat(index, n) if kind == 0 else range(index, index+n)):
                    state, a, b = items[pos][state]
                    scale = a*scale % MOD
                    shift = (a*shift+b+pos) % MOD
                reply.append((state, (initial*scale+shift) % MOD))
        answers.append(tuple(reply))
    return answers


def ledger(rng, profile):
    n = (4097, 3073, 1025)[profile]
    spec = tuple(rng.randrange(-40, 42) for _ in range(n))
    requests = []
    for t in range(64):
        changes = (int(t % 4 == 1), 3 if t % 12 == 11 else 0, n//3)[profile]
        edits = tuple((rng.randrange(n), rng.randrange(-55, 56)) for _ in range(changes))
        if edits and t % 3:
            edits += ((edits[-1][0], 1),)
        spans = [(0, n)] if profile == 0 else []
        for _ in range((1, 7, 16)[profile]):
            start = rng.randrange(n)
            end = min(n, start + (32 if profile == 2 else n))
            spans.append((start, rng.randrange(start, end+1)))
        if t % 9 == 0:
            spans.append((n, n))
        requests.append((edits, tuple(spans)))
    return spec, requests


def affine(rng, profile):
    n, states = ((11, 5), (39, 13), (257, 7))[profile]

    def item():
        return tuple((rng.randrange(states), rng.randrange(16), rng.randrange(-31, 32))
                     for _ in range(states))

    spec = tuple(item() for _ in range(n))
    requests = []
    for t in range(64):
        edits = tuple((rng.randrange(n), item()) for _ in range((int(t % 9 == 2), 7, 2)[profile]))
        if edits and t % 3:
            edits += ((edits[-1][0], item()),)
        commands = []
        for j in range((5, 20, 10)[profile]):
            if profile == 2 and j % 2:
                i = rng.randrange(n)
                commands.append((1, i, rng.randrange(n-i+1)))
            else:
                i = rng.randrange(3 if profile == 0 else n)
                length = rng.randrange((4096, 13, 121)[profile])
                commands.append((0, i, length))
        if t % 7 == 0:
            commands.extend(((0, 0, 0), (1, n, 0)))
        requests.append((edits, rng.randrange(states), rng.randrange(MOD), tuple(commands)))
    return spec, requests


def streams():
    for group, factory, names in (
            ("ledger", ledger, ("close", "overlap", "rewrite")),
            ("affine", affine, ("long", "short", "mixed"))):
        for i, profile in enumerate(names):
            for seed in SEEDS:
                yield group, f"{profile}/{seed}", factory(Random(seed + i), i)
