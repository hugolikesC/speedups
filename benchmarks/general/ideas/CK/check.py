"""Differential and boundary checks without the demonstration's read meter."""

from itertools import product

from experiment import Decision, direct, examples


def compare(cells, n, test, quantifier, batches):
    state = list(cells)
    hint = Decision(cells, n, test, quantifier, watch=False)
    watch = Decision(cells, n, test, quantifier)
    for edits in batches:
        for key, value in edits:
            state[key] = value
        expected = direct(state, n, test, quantifier)
        assert hint.apply(edits) is expected
        assert watch.apply(edits) is expected
        w = watch.work
        assert w.distinct - w.released == len(watch._proof or ()) <= 64
    return watch.work


def main():
    for _, *args in examples():
        compare(*args)

    # Rereads, indirect selection, duplicated writes, empty and bulk batches.
    def routed(a, i):
        j = 2 + a[i]
        return a[j] + a[j] + a[j] > 0

    for reduce in (any, all):
        assert compare([], 0, routed, reduce, [(), ()]).logs == 0
        for state in product(range(2), repeat=4):
            batches = [(), (), [(3, state[3])]]
            for bits in product(range(2), repeat=4):
                for key, value in enumerate(bits):
                    batches.append([(key, 1 - value), (key, value)])
                    batches.append([(key ^ 1, bits[key ^ 1])])
                batches.extend([(), list(enumerate(bits)) * 3])
            compare(state, 2, routed, reduce, batches)

    # A selector switches the proof to a new key, then the new key flips it.
    w = compare([0, 0, 1, 1, 0], 1, routed, any,
                [(), [(4, 1)], [(4, 0)], [(0, 1)], [(2, 0)], [(3, 0)]])
    assert (w.installs, w.hits, w.probes) == (2, 2, 4)

    # A write to the final key beyond the capture limit must never be missed.
    for size in (3, 4, 64, 65):
        def full(a, i):
            return all(a[j] == 1 for j in range(size))

        w = compare([1] * (size + 1), 1, full, any,
                    [(), [(size, 0)], [(size, 1)], [(size - 1, 0)]])
        assert w.hits == int(4 <= size <= 64)
        assert w.peak == min(64, size)

    # A bulk batch bypasses probes even when its last write changes the answer.
    w = compare([1] * 5, 1, lambda a, i: all(a[j] == 1 for j in range(4)), any,
                [(), [(4, 0)], [(4, 1)] * 8 + [(3, 0)]])
    assert w.installs == 1 and w.probes == w.hits == 0
    print("Decision checks passed.")


if __name__ == "__main__":
    main()
