"""Compare queued Boolean DAG updates and a selector for temporal reuse."""

from dataclasses import dataclass
from heapq import heappop, heappush
from operator import and_, or_, xor
from random import Random


@dataclass
class Work:
    gates: int = 0       # gate starts, including short circuits and aborts
    short: int = 0       # right operand skipped
    edges: int = 0       # successor references examined
    heap: int = 0        # pushes, also pops
    reads: int = 0       # recursive demand calls, including input and memo hits
    hits: int = 0        # intermediate or endpoint memo hits
    stores: int = 0      # scratch writes, including source mask updates
    drops: int = 0       # scratch entries discarded
    flips: int = 0       # recorded input changes
    net: int = 0         # source keys copied or passed to the final scheduler
    commits: int = 0     # writes to the persistent bit array
    replay: int = 0      # extra queued items read to decode answers
    extracts: int = 0    # watched bits read from packed words
    scan: int = 0        # selector source visits, queue rows and rollback keys
    probes: int = 0      # selector insert attempts for watched indices
    keys: int = 0        # distinct selector keys later discarded
    pulls: int = 0       # blocks using demand histories
    aborts: int = 0      # over-budget attempts rolled back


class BudgetSpent(Exception):
    pass


def initial(inputs, gates):
    values = list(inputs)
    for op, a, b in gates:
        values.append(op(values[a], values[b]))
    return values


class Engine:
    """One run accepts 0..32 edits. All nodes are observable between runs."""

    def __init__(self, inputs, gates, mode):
        self.n = len(inputs)
        self.gates = gates
        self.bits = initial(inputs, gates)
        self.mode = mode
        self.w = Work()
        if mode != "dense":
            self.users = [[] for _ in self.bits]
            for i, (_, a, b) in enumerate(gates, self.n):
                self.users[a].append(i)
                self.users[b].append(i)

    def _read(self, i, memo, full):
        # Scalar and packed demand use the same cache and short-circuit rule.
        w = self.w
        w.reads += 1
        if i < self.n:
            return memo.get(i, self.bits[i] * full)
        prior = memo.get(i)
        if prior is not None:
            w.hits += 1
            return prior
        if self.mode == "auto":
            if self.remaining == 0:
                raise BudgetSpent
            self.remaining -= 1
        w.gates += 1
        op, a, b = self.gates[i - self.n]
        left = self._read(a, memo, full)
        if (op is and_ and left == 0) or (op is or_ and left == full):
            w.short += 1
            value = left
        else:
            value = op(left, self._read(b, memo, full))
        memo[i] = value
        w.stores += 1
        return value

    def _propagate(self, sources, memo, last, forward=False):
        # Either propagate whole time words or settle only the final state.
        bits, w = self.bits, self.w
        full = (2 << last) - 1
        pending, queued = [], set()

        def notify(i):
            w.edges += len(self.users[i])
            for j in self.users[i]:
                if j not in queued:
                    queued.add(j)
                    heappush(pending, j)
                    w.heap += 1

        for src in sources:
            notify(src)
        while pending:
            i = heappop(pending)
            op, a, b = self.gates[i - self.n]
            if forward:
                w.gates += 1
                word = op(memo.get(a, bits[a] * full), memo.get(b, bits[b] * full))
                if word != bits[i] * full:
                    memo[i] = word
                    w.stores += 1
                    notify(i)
                continue
            if i in memo:
                value = memo[i] >> last
                w.hits += 1
            else:
                value = op(bits[a], bits[b])
                w.gates += 1
            if value != bits[i]:
                bits[i] = value
                w.commits += 1
                notify(i)

    def _scalar(self, edits):
        # Resolve just the current watches. Cache until the next effective edit.
        memo, net, answers = {}, set(), []
        bits, w = self.bits, self.w
        for s, value, watch in edits:
            old = bits[s]
            if old != value:
                w.flips += 1
                w.drops += len(memo)
                memo.clear()
                if s in net:
                    net.remove(s)
                else:
                    net.add(s)
                bits[s] = value
                w.commits += 1
            if net:
                out = tuple(self._read(i, memo, 1) for i in watch)
            else:
                out = tuple(bits[i] for i in watch)
            answers.append((old, out))
        w.net += len(net)
        self._propagate(net, memo, 0)
        w.drops += len(memo)
        return tuple(answers)

    def _choose(self, memo, last, edits):
        # Visits from sources with temporary flips vanish in the endpoint pass.
        w = self.w
        w.scan += len(memo)
        credit = sum(len(self.users[i]) for i, word in memo.items()
                     if word >> last == self.bits[i])
        count = 0
        for _, _, watch in edits:
            w.scan += 1
            count += len(watch)
            if count > credit:
                return "forward"
        seen = {}
        for _, _, watch in edits:
            w.scan += 1
            for i in watch:
                seen[i] = None
                w.probes += 1
                if 2 * len(seen) > count:
                    w.keys += len(seen)
                    return "forward"
        w.keys += len(seen)
        # Forward must start at least ceil(credit/2) gates. Some could
        # also have an input with a persistent change, so savings may be zero.
        # Charge on entry, before descending into a potentially large subtree.
        self.remaining = credit // 2
        try:
            for i in seen:
                self._read(i, memo, (2 << last) - 1)
        except BudgetSpent:
            w.aborts += 1
            w.scan += len(memo)
            for i in tuple(memo):
                if i >= self.n:
                    del memo[i]
                    w.drops += 1
            return "forward"
        return "pull"

    def run(self, edits):
        if not edits:
            return ()
        if self.mode == "scalar":
            return self._scalar(edits)
        bits, w = self.bits, self.w
        k = len(edits)
        full, last = (1 << k) - 1, k - 1
        memo, receipts = {}, []
        for j, (src, value, _) in enumerate(edits):
            word = memo.get(src, bits[src] * full)
            old = word >> last
            receipts.append(old)
            if old != value:
                memo[src] = word ^ ((1 << k) - (1 << j))
                w.stores += 1
                w.flips += 1
        w.replay += k
        if not memo:
            return tuple((old, tuple(bits[i] for i in edit[2]))
                         for old, edit in zip(receipts, edits))

        answers = []
        if self.mode != "dense":
            sources = tuple(memo)
            w.net += len(sources)
        mode = self._choose(memo, last, edits) if self.mode == "auto" else self.mode
        if mode == "dense":
            words = [memo.get(i, bits[i] * full) for i in range(self.n)]
            for op, a, b in self.gates:
                words.append(op(words[a], words[b]))
            w.gates += len(self.gates)
            w.stores += len(words)
            w.drops += len(words)
            for j, old in enumerate(receipts):
                watch = edits[j][2]
                answers.append((old, tuple((words[i] >> j) & 1 for i in watch)))
                w.extracts += len(watch)
            self.bits = [word >> last for word in words]
            w.commits += len(words)
            w.drops += len(memo)
            return tuple(answers)

        if mode == "forward":
            self._propagate(sources, memo, last, True)
        for j, old in enumerate(receipts):
            watch = edits[j][2]
            if self.mode == "pull":
                out = tuple((self._read(i, memo, full) >> j) & 1 for i in watch)
            else:
                out = tuple((memo.get(i, bits[i] * full) >> j) & 1 for i in watch)
            answers.append((old, out))
            w.extracts += len(watch)
        if mode == "forward":
            for i, word in memo.items():
                bits[i] = word >> last
            w.commits += len(memo)
        else:
            assert mode == "pull"
            w.pulls += 1
            # Discard transient flips outside the demanded histories. Reuse
            # their last lanes when the final-state pass reaches those gates.
            net = []
            for i in sources:
                value = memo[i] >> last
                if value != bits[i]:
                    bits[i] = value
                    net.append(i)
            w.commits += len(net)
            self._propagate(net, memo, last)
        w.drops += len(memo)
        return tuple(answers)


SEEDS = (17, 101, 1009)
MODES = ("scalar", "dense", "forward", "pull", "auto")


def catalog(seed, family, count=128):
    """A shared tool, a required part and two pairs of substitutes per kit."""
    rng = Random(seed)
    inputs = (0,) + tuple(int(rng.random() < 0.7) for _ in range(5 * count))
    gates, roots = [], []
    for i in range(count):
        part = 1 + 5 * i
        at = len(inputs) + len(gates)
        gates.extend(((and_, 0, part), (or_, part + 1, part + 2),
                      (and_, at, at + 1), (or_, part + 3, part + 4),
                      (and_, at + 2, at + 3)))
        roots.append(at + 4)
    blocks = []
    current = list(inputs)
    for block in range(8):
        panel = rng.sample(range(count), 4)
        q = []
        for j in range(32):
            k = rng.choice(panel)
            if family == "hidden":
                # Edit a required part while the common tool is missing.
                s = 1 + 5 * rng.randrange(count)
                watch = tuple(roots[i] for i in rng.sample(range(count), 8))
            else:
                s = 0 if j % 4 in (0, 3) else 1 + 5 * k + rng.randrange(5)
                if family == "shortlist":
                    watch = (roots[k], roots[panel[0]], roots[panel[-1]])
                elif family == "rotate":
                    watch = (roots[(32 * block + j) % count],)
                else:
                    assert family == "all"
                    watch = tuple(roots)
            # Temporary tool tests cancel in most blocks but sometimes persist.
            noop = (j == 31 and block in (2, 5)) if s == 0 else rng.random() < 0.2
            value = current[s] ^ int(not noop)
            current[s] = value
            q.append((s, value, watch))
        blocks.append(tuple(q))
    return inputs, gates, blocks


def unrelated(seed):
    # A small flashing panel while the observer watches a static parity tree.
    rng = Random(seed)
    inputs = (0,) + tuple(rng.randrange(2) for _ in range(512))
    gates = [(and_, 0, 1 + j) for j in range(32)]
    level = list(range(1, 513))
    while len(level) > 1:
        first = len(inputs) + len(gates)
        gates.extend((xor, a, b) for a, b in zip(level[::2], level[1::2]))
        level = list(range(first, first + len(level) // 2))
    block = tuple((0, 1 - j % 2, (level[0],)) for j in range(32))
    return inputs, gates, [block] * 8


def compare(inputs, gates, blocks, totals=None):
    engines = [Engine(inputs, gates, mode) for mode in MODES]
    if totals is not None:
        for e in engines:
            e.w = totals[e.mode]
    sources, saved = list(inputs), []
    for edits in blocks:
        expected = []
        final = initial(sources, gates)
        for s, value, watch in edits:
            old, sources[s] = sources[s], value
            final = initial(sources, gates)
            expected.append((old, tuple(final[i] for i in watch)))
        expected = tuple(expected)
        results = []
        for e in engines:
            before = e.w.gates
            reply = e.run(edits)
            assert reply == expected and e.bits == final
            cost = e.w.gates - before
            if e.mode == "forward":
                forward = cost
            if e.mode == "auto":
                assert cost <= 2 * forward
            elif e.mode != "scalar":
                assert cost <= len(gates)
            results.append(reply)
        saved.append((results, expected))
    del e, engines
    for results, expected in saved:
        assert all(reply == expected for reply in results)


def checks():
    # Cancellation, blocked paths, duplicate operands, and pulse across blocks.
    inputs = (0, 1)
    gates = [(and_, 0, 1), (xor, 2, 1), (xor, 2, 2)]
    q = ((0, 1, (3, 2, 2, 0)), (0, 0, (2, 3, 4)))
    compare(inputs, gates, [(), q, q * 15 + q[:1], q[1:], ((0, 1, ()),),
                            ((1, 1, (2, 3, 4)),)])
    # Four cancelled edges enter just two gates. A third demanded XOR
    # exceeds the two-start budget, so automatic replay uses 2 + 2 starts.
    gates = [(and_, 0, 0), (or_, 0, 0), (xor, 1, 1), (xor, 4, 1), (xor, 5, 1)]
    q = tuple((0, b, (6,)) for b in (1, 0, 1, 0))
    totals = {mode: Work() for mode in MODES}
    compare(inputs, gates, [q], totals)
    assert (totals["auto"].gates, totals["forward"].gates) == (4, 2)
    # All four gates still have a net change on the other input.
    gates = [(and_, 0, 1)] * 4 + [(xor, 2, 3), (xor, 8, 3)]
    q = tuple((s, b, (9,)) for s, b in ((0, 1), (1, 1), (0, 0), (0, 0)))
    totals = {mode: Work() for mode in MODES}
    compare((0, 0, 0, 1), gates, [q], totals)
    assert (totals["auto"].gates, totals["forward"].gates) == (6, 4)
    for seed in SEEDS:
        rng = Random(seed)
        for _ in range(12):
            inputs = tuple(rng.randrange(2) for _ in range(9))
            gates = [(rng.choice((and_, or_, xor)), rng.randrange(i), rng.randrange(i))
                     for i in range(9, 49)]
            blocks = []
            for length in (0, 1, 2, 7, 13, 30, 31, 32):
                blocks.append(tuple((rng.randrange(9), rng.randrange(2),
                                     tuple(rng.randrange(49) for _ in range(rng.randrange(9))))
                                    for _ in range(length)))
            compare(inputs, gates, blocks)


def main():
    checks()
    for family in ("shortlist", "rotate", "hidden", "all", "unrelated"):
        totals = {mode: Work() for mode in MODES}
        edits = watches = 0
        for seed in SEEDS:
            inputs, gates, blocks = (unrelated(seed) if family == "unrelated"
                                     else catalog(seed, family))
            compare(inputs, gates, blocks, totals)
            edits += sum(len(q) for q in blocks)
            watches += sum(len(watch) for q in blocks for _, _, watch in q)
        print(family, "edits", edits, "watches", watches,
              "setup gates", len(gates) * len(SEEDS))
        for mode, counts in totals.items():
            print(mode, counts)
    print("All receipts, ordered watches, saved replies and final nodes agree.")


if __name__ == "__main__":
    main()
