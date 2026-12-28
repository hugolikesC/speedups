"""Check the result, no duplicate calls and the prefix bound on extra calls."""

from itertools import product
from random import Random

from experiment import Predictor, clear, compare, free, numeric


def verify(trace, depth, capacity, veto=False):
    p = Predictor(capacity, depth, (lambda item: item[0] % 2 == 0) if veto else None)
    baseline = calls = extra = 0
    for key, flags in trace:
        seen = []
        items = list(enumerate(flags))

        def test(item):
            seen.append(item[0])
            return item[1]

        answer = p.accept(key, items, test)
        assert answer is all(flags)
        assert len(seen) == len(set(seen))
        rank = flags.index(False) + 1 if False in flags else len(flags)
        assert len(seen) <= rank + 1
        assert not answer or len(seen) == len(flags)
        baseline += rank
        calls += len(seen)
        extra += len(seen) > rank
        assert extra == p.work.extra and calls <= baseline + extra
        assert not depth or extra * (2 * depth + 1) <= baseline
    assert len(p.table) == capacity
    return p.work


def random_rows(seed):
    draw = Random(seed).random
    for _ in range(1500):
        key = int(draw() * 50)
        n = int(draw() * 34)
        flags = [True] * n
        if n and draw() < 0.9:
            flags[-1 - (key % 3) % n] = False
        if n and draw() < 0.25:
            flags[int(draw() * n)] = False
        yield key, flags


def main():
    # Every triple of lists of up to four Boolean tests, one shared slot.
    inputs = [(0, bits) for n in range(5)
              for bits in product((False, True), repeat=n)]
    for trace in product(inputs, repeat=3):
        verify(trace, 2, 1)

    # Front-anchored prediction outside a shortened list, then two failures.
    train = [(1, [True] * 5 + [False] + [True] * n) for n in (6, 7)]
    assert verify(train + [(1, [True, True])], 2, 1).invalid == 1
    hit = verify(train + [(1, [False] * 8)], 2, 1)
    assert hit.stops == 1 and not hit.extra
    assert verify(train + [(1, [True] * 8)], 2, 1, True).vetoes == 1

    for seed in (1, 2):
        for depth in (0, 1, 2, 8):
            for veto in (False, True):
                verify(random_rows(seed), depth, 3, veto)
        for kind, ok in (("cells", numeric), ("discs", clear), ("calendar", free),
                         ("shuffle", numeric), ("pass", numeric)):
            compare(kind, ok, seed)
    _, _, (base, _, learned) = compare("cycle", numeric)
    assert learned.calls * 17 == base.calls * 18
    _, _, (base, _, learned, guarded) = compare("long", numeric)
    assert learned.octets > base.octets == guarded.octets
    assert guarded.gates == guarded.vetoes == 80
    _, _, (base, _, learned, guarded) = compare("hidden", numeric)
    assert learned.stops == learned.probes == 238
    assert learned.calls == base.calls == guarded.calls
    assert learned.octets > base.octets == guarded.octets
    assert guarded.gates == guarded.vetoes == 1
    print("Passed 29,791 triples, targeted cases, mixed streams and examples.")


if __name__ == "__main__":
    main()
