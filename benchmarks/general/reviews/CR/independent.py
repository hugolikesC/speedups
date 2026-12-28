"""An independent byte gather and an optional comparison with the prior plan."""

from itertools import product
from operator import itemgetter
from random import Random
import sys


def coalesce(spans):
    start = None
    for a, b in spans:
        if a == b:
            continue
        if start is None:
            start = a
        elif end != a:
            yield start, end
            start = a
        end = b
    if start is not None:
        yield start, end


class Gather:
    """A precompiled view join. Sharing is an optional setup-only decision."""

    def __init__(self, spans, share=True):
        runs = tuple(coalesce(spans))
        self.n = len(runs)
        self.lookups = self.inserts = 0
        self.expand = None
        basis = runs
        if share and self.n >= 32:
            positions = {}
            order = []
            for run in runs:
                order.append(positions.setdefault(run, len(positions)))
                if 2 * len(positions) > self.n:  # final sharing test is unreachable
                    break
                if len(order) == 32 and len(positions) > 16:
                    break
            self.lookups, self.inserts = len(order), len(positions)
            if self.lookups == self.n and 2 * self.inserts <= self.n:
                basis = positions  # insertion order agrees with assigned indices
                self.expand = itemgetter(*order)
        self.u = len(basis)
        self.pick = itemgetter(*(slice(a, b) for a, b in basis)) if self.u else None

    def __call__(self, source):
        if not self.u:
            return b""
        pieces = self.pick(memoryview(source))
        if self.u == 1:
            pieces = (pieces,)
        if self.expand is not None:
            pieces = self.expand(pieces)
        return b"".join(pieces)


def extend(spans, prepare):
    """Keep successful bulk projections and replace only large direct misses."""
    first = prepare(spans)
    if first.mode != "direct" or len(spans) < 32:
        return first
    return Gather(spans)


def reference(data, spans):
    return bytes(data[i] for a, b in spans for i in range(a, b))


def shuffle(rng, n):
    values = list(range(n))
    for i in range(n - 1, 0, -1):
        j = int((i + 1) * rng.random())
        values[i], values[j] = values[j], values[i]
    return values


def layouts(rng):
    # Indexed triangles on a deformable 12 x 12 grid. Storage order is shuffled.
    storage = shuffle(rng, 169)
    grid = []
    for y in range(12):
        for x in range(12):
            i = y * 13 + x
            a, b, c, d = (storage[j] for j in (i, i + 1, i + 13, i + 14))
            grid.extend((a, b, d, a, d, c) if rng.random() < 0.5
                        else (a, b, c, b, d, c))
    yield "mesh", grid, 4
    ids = shuffle(rng, 864)
    yield "ordered", range(864), 4
    yield "unique", ids, 1
    yield "bait", ids[:8] * 4 + ids[32:], 1
    yield "miss", ids[:32] * 27, 4


def trial(name, indices, frames, rng, original):
    # Three two-byte position fields, then six bytes of other attributes.
    spans = tuple((12 * i + j, 12 * i + j + 2) for i in indices for j in (0, 2, 4))
    plain, shared = Gather(spans, False), Gather(spans)
    prior = original.prepare(spans) if original else None
    hybrid = extend(spans, original.prepare) if original else None
    counts = original.Counts() if original else None
    saved = []
    for _ in range(frames):
        data = bytes(int(256 * rng.random()) for _ in range(12 * 864))
        expected = reference(data, spans)
        answers = [plain(data), shared(data)]
        if prior is not None:
            answers.append(prior(data, counts))
            answers.append(hybrid(data))
        for reply in answers:
            assert type(reply) is bytes and reply == expected
            saved.append((reply, expected))
    # Every run in these layouts is one position, separated by attributes.
    assert plain.u == shared.n == len(indices)
    assert shared.u == (169 if name == "mesh" else 864)
    print(name, "frames", frames, "K", len(spans), "R", shared.n,
          "lookups/inserts", shared.lookups, shared.inserts,
          "output", len(expected) * frames)
    for tag, g in (("compiled", plain), ("adaptive", shared)):
        expanded = g.n if g.expand is not None else 0
        print(tag, "selectors/indices", g.u, expanded,
              "views", frames * (1 + g.u), "getter_calls", frames * (1 + bool(expanded)),
              "tuple_slots", frames * (g.u + expanded), "join_inputs", frames * g.n)
    if prior is not None:
        print("prior", prior.mode, "setup", prior.inspected, "pairs", counts.pairs,
              "pieces", counts.parts, "views", counts.views, "temp", counts.temporary)
        assert counts.output == len(expected) * frames
        assert isinstance(hybrid, Gather) == (prior.mode == "direct")
    return saved


def check():
    bounds = tuple((a, b) for b in range(4) for a in range(b + 1))
    total = 0
    for triple in product(bounds, repeat=3):
        for spans in (triple, triple * 32):
            a, b = Gather(spans), Gather(spans[::-1], False)
            old = a(b"xyz")
            assert b(b"abc") == reference(b"abc", spans[::-1])
            assert a(b"def") == reference(b"def", spans)
            del a, b
            assert old == reference(b"xyz", spans)
            total += 1
    assert Gather(())(b"") == b""
    print(total, "small cases and an empty request passed")


def main(original=None):
    check()
    for seed in (29, 83):
        print("seed", seed)
        rng = Random(seed)
        saved = []
        for args in layouts(rng):
            saved.extend(trial(*args, rng, original))
        assert all(got == want for got, want in saved)
    print("OK")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        import experiment
        main(experiment)
    else:
        main()
