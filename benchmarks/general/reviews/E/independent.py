"""Exact demand and cancellation for integer rollups. Python 3.10+."""

from random import Random


class Run:
    """One request. The counters are observations, never policy inputs."""

    def __init__(self, tape, sources):
        self.tape = tape
        self.sources = sources
        self.values = {}
        self.opened = []
        self.size = self.terms = self.probes = self.links = 0
        self.products = self.updates = self.peak = self.bits = 0
        self.keys = self.spans = self.stack = self.guards = 0

    def compute(self, i):
        node = self.tape[i]
        if i < self.sources:
            self.opened.append(i)
            self.size += len(node)
            value = node.count(1)
        else:
            value = 0
            for child, weight in node:
                value += weight * self.values[child]
            self.terms += len(node)
        self.values[i] = value

    def decline(self, row, cost, budget):
        self.guards += 1
        if cost > budget:
            return True
        for amount in row.values():
            self.guards += 1
            if amount.bit_length() > 32:
                return True
        return False

    def counts(self):
        return (len(self.opened), self.size, len(self.values), self.probes,
                self.links, self.products, self.updates, self.terms,
                self.peak, self.bits, self.keys, self.spans, self.stack, self.guards)


def direct(run, order):
    for i in range(len(run.tape)):
        run.compute(i)
    return tuple(run.values[i] for i in order)


def live(run, order):
    """Four-credit backwards planning specialized to one output per job."""
    need = 0
    for q in order:
        need |= 1 << q
    right = i = len(run.tape)
    spans = []
    credit = 4
    while i and credit and need:
        i -= 1
        credit -= 1
        run.probes += 1
        bit = 1 << i
        if need & bit:
            need ^= bit
            if i >= run.sources:
                row = run.tape[i]
                run.links += len(row)
                for j, _ in row:
                    need |= 1 << j
        else:
            credit = min(8, credit + 4)
            if i + 1 < right:
                spans.append((i + 1, right))
            right = i
    run.spans = len(spans)
    for j in range(0 if need else i, right):
        run.compute(j)
    for a, b in reversed(spans):
        for j in range(a, b):
            run.compute(j)
    return tuple(run.values[i] for i in order)


def resolve(run, targets):
    """Walk only reachable definitions. Execute each in source order once."""
    seen = set(targets)
    todo = [q for q in seen if q >= run.sources]
    while todo:
        run.stack = max(run.stack, len(todo))
        node = run.tape[todo.pop()]
        run.probes += 1
        run.links += len(node)
        for j, _ in node:
            if j not in seen:
                seen.add(j)
                if j >= run.sources:
                    todo.append(j)
    run.keys = len(seen)
    for i in sorted(seen):
        run.compute(i)


def reachable(run, order):
    resolve(run, order)
    return tuple(run.values[i] for i in order)


def add(run, row, key, amount):
    """Net a contribution and return the change in occupied entries."""
    run.updates += 1
    old = row.get(key, 0)
    new = old + amount
    run.bits = max(run.bits, amount.bit_length(), new.bit_length())
    if new:
        row[key] = new
    elif old:
        del row[key]
    return bool(new) - bool(old)


class Weights:
    """Sparse coefficients indexed by unfinished node and requested output."""

    def __init__(self, run, order):
        self.run = run
        self.rows = {}
        self.count = 0
        self.answers = dict.fromkeys(order, 0)

    def add(self, i, output, amount):
        run = self.run
        row = self.rows.get(i)
        if row is None:
            row = self.rows[i] = {}
        self.count += add(run, row, output, amount)
        run.peak = max(run.peak, self.count)
        if not row:
            del self.rows[i]

    def finish(self, order):
        # This also works halfway through substitution. Remaining terms
        # can refer to whole intermediate jobs, not just source records.
        run = self.run
        resolve(run, self.rows)
        for i, row in self.rows.items():
            for q, amount in row.items():
                self.answers[q] += amount * run.values[i]
                run.terms += 1
        return tuple(self.answers[q] for q in order)


def net(run, order):
    """Combine quantities at each depth before expanding another level."""
    weights = Weights(run, order)
    for q in weights.answers:
        if q < run.sources:
            weights.add(q, q, 1)
            continue
        level = {}
        add(run, level, q, 1)
        run.peak = max(run.peak, weights.count + 1)
        while level:
            below = {}
            while level:
                i, amount = level.popitem()
                row = run.tape[i]
                run.probes += 1
                run.links += len(row)
                run.products += len(row)
                for j, factor in row:
                    if j < run.sources:
                        weights.add(j, q, amount * factor)
                    else:
                        add(run, below, j, amount * factor)
                    run.peak = max(run.peak, weights.count + len(level) + len(below))
            level = below
    return weights.finish(order)


def signed(run, order, guard=False):
    """Substitute each definition once after its consumers have contributed."""
    weights = Weights(run, order)
    if guard:
        run.guards += 1
        if len(weights.answers) > 4:
            return reachable(run, order)
    for q in weights.answers:
        weights.add(q, q, 1)
    budget = 4 * len(run.tape)
    for i in range(len(run.tape) - 1, run.sources - 1, -1):
        if not weights.rows:
            break
        run.probes += 1
        row = weights.rows.get(i)
        if not row:
            continue
        children = run.tape[i]
        cost = len(row) * len(children)
        if guard and run.decline(row, cost, budget):
            break
        budget -= cost
        del weights.rows[i]
        weights.count -= len(row)
        run.links += len(children)
        run.products += cost
        for j, factor in children:
            for q, amount in row.items():
                weights.add(j, q, factor * amount)
    return weights.finish(order)


def guarded(run, order):
    return signed(run, order, guard=True)


METHODS = (direct, live, reachable, net, signed, guarded)


def examples(seed):
    """Each manifest byte indicates a handling category. Category 1 needs a pad."""
    rng = Random(seed)
    raw = [rng.randbytes(512) for _ in range(72)]
    sizes = [rng.randrange(1, 5) for _ in raw]
    tape = raw.copy()

    def job(*terms):
        tape.append(terms)
        return len(tape) - 1

    def pack(group):
        return job(*((i, sizes[i]) for i in group))

    def assembly(ids):
        ids = list(ids)
        rng.shuffle(ids)
        return job(*((pack(ids[i:i + 8]), 1) for i in range(0, len(ids), 8)))

    groups = [pack(range(i, 72, 9)) for i in range(9)]
    yield "subset", tuple(tape), 72, (groups[7], groups[1], groups[7])
    ids = list(range(72))
    rng.shuffle(ids)
    for name in ("repacked", "shared", "nested"):
        tape = raw.copy()
        if name == "repacked":
            a = assembly(ids[:64])
            b = assembly(ids[4:68])
            c = assembly(ids[:60] + ids[68:])
        else:
            core = assembly(ids[:60])

            def extend(start, widths):
                bundle = core
                for length in widths:
                    extra = pack(ids[start:start + length])
                    bundle = job((bundle, 1), (extra, 1))
                    start += length
                return bundle

            a = extend(60, [4])
            b = extend(64, [2, 2] if name == "nested" else [4])
            c = extend(68, [1, 1, 2] if name == "nested" else [4])
        ab = job((b, 1), (a, -1))
        ac = job((c, 1), (a, -1))
        yield name, tuple(tape), 72, (ac, ab, ac)

    tape = raw.copy()
    a, b = assembly(ids[:36]), assembly(ids[36:])
    delta = job((a, 1), (b, -1))
    yield "disjoint", tuple(tape), 72, (delta,)

    tape = raw.copy()
    base = assembly(ids[:64])
    totals = tuple(job((base, 1), (ids[64 + i % 8], i + 1)) for i in range(16))
    yield "wide", tuple(tape), 72, totals[::-1] + totals[:2]

    tape = [bytes(rng.randrange(2, 16) for _ in range(32)) for _ in range(80)]
    last = 0
    for i in range(1, 80):
        last = job((last, 2), (i, 1))
    yield "doubling", tuple(tape), 80, (last,)


def reference(tape, sources, order):
    values = [sum(tag == 1 for tag in raw) for raw in tape[:sources]]
    for row in tape[sources:]:
        values.append(sum(values[j] * c for j, c in row))
    return tuple(values[i] for i in order)


def support(tape, sources, order):
    # Test oracle only. Propagate every source basis vector forwards.
    basis = [tuple(int(i == j) for j in range(sources)) for i in range(sources)]
    for row in tape[sources:]:
        basis.append(tuple(sum(basis[i][k] * c for i, c in row)
                           for k in range(sources)))
    return [k for k in range(sources) if any(basis[q][k] for q in order)]


def compare(tape, sources, order, name=""):
    expected = reference(tape, sources, order)
    essential = support(tape, sources, order)
    saved = []
    for method in METHODS:
        run = Run(tape, sources)
        result = method(run, order)
        if type(result) is not tuple or any(type(x) is not int for x in result):
            raise AssertionError("answer type")
        if run.opened != sorted(set(run.opened)):
            raise AssertionError("repeated or reordered source")
        if method in (signed, net) and run.opened != essential:
            raise AssertionError("incorrect source support")
        if result != expected:
            raise AssertionError((name, method.__name__, result, expected))
        saved.append(result)
        if name:
            print(f"{name:9} {method.__name__:9}", *run.counts())
        run.values.clear()
    return expected, saved


def random_cases():
    # Opposite answers must not cancel one another. The third node cancels
    # exactly. The fourth is wide enough to force the budget fallback.
    tape = (b"\1\1", ((0, -1),), ((0, 1), (1, 1)), ((0, 1), (0, -1)) * 16)
    yield tape, 1, (1, 0, 2, 3, 1)
    # Exercise the width fallback on a nonzero 80-bit result too.
    chain = [b"\1"] + [b"\0"] * 79
    root = 0
    for i in range(1, 80):
        chain.append(((root, 2), (i, 1)))
        root = len(chain) - 1
    yield tuple(chain), 80, (root, root)
    for seed in (1777, 2939):
        rng = Random(seed)
        for _ in range(160):
            n = rng.randint(1, 9)
            tape = [bytes(rng.randrange(5) for _ in range(31)) for _ in range(n)]
            for _ in range(rng.randint(1, 10)):
                tape.append(tuple((rng.randrange(len(tape)), rng.randint(-3, 3))
                                  for _ in range(rng.randrange(4))))
            order = tuple(rng.randrange(len(tape)) for _ in range(rng.randrange(8)))
            yield tuple(tape), n, order


def main():
    print("case method sources bytes values probes links products updates terms",
          "peak bits keys spans stack guards")
    saved = []
    for seed in (173, 419, 881):
        for name, tape, n, order in examples(seed):
            saved.append(compare(tape, n, order, name if seed == 173 else ""))
    for case in random_cases():
        saved.append(compare(*case))
    for expected, replies in saved:
        if any(result != expected for result in replies):
            raise AssertionError("a saved reply changed")
    print(len(saved), "cases passed across", len(METHODS), "methods including saved replies.")


if __name__ == "__main__":
    main()
