"""Small graph enumeration and boundary checks for experiment.py."""

from itertools import product

from experiment import Runs


def _require(ok):
    if not ok:
        raise AssertionError("differential check failed")


def _compare(edges, budget, lengths):
    size = len(edges)
    index = Runs(size, edges.__getitem__, block_bytes=budget)
    count = 0
    saved = None
    for n in lengths:
        for s in range(size):
            i, value, data = s, 10 * s - n, b""
            for _ in range(n):
                i, amount, label = edges[i]
                value += amount
                data += label
            got = index.run(s, n, 10 * s - n)
            _require(got == (i, value, data) and type(got[2]) is bytes)
            if saved is None:
                saved = got, (i, value, data)
            count += 1
    w = index.work
    _require(w.rows == size and w.visits == 5 * size and w.steps == 0)
    _require(w.live <= budget * w.rings and w.live <= w.repeated)
    del index
    _require(saved[0] == saved[1])
    return count


def check():
    graphs = variants = requests = 0
    for size in range(1, 5):
        for targets in product(range(size), repeat=size):
            graphs += 1
            for mask in range(1 << size):
                labels = [bytes((i,)) * (i + 1) if mask & (1 << i) else b""
                          for i in range(size)]
                edges = [(j, i - 2, labels[i]) for i, j in enumerate(targets)]
                lengths = (8 * size, 0, 1, 2, 3, 4, 5, 7, 8, 9, 33, 16, 15)
                requests += _compare(edges, 11, lengths)
                variants += 1

    # Long silent stretches, tail branches, several kinds of empty cycle slices.
    edges = [(max(i - 1, 0), i - 60, b"ab" if i % 17 == 0 else b"")
             for i in range(130)]
    edges[0] = (2, 7, b"")
    edges[1] = (0, 8, b"xyz")
    edges[129] = (64, -2, b"K")
    for cap in (0, 1, 4096):
        _compare(edges, cap, (1040, 0, 1, 2, 3, 63, 64, 65, 127, 128, 129, 2053))

    huge = 10**40 + 1
    silent = Runs(2, lambda s: (1 - s, 2 - s, b""))
    _require(silent.run(0, huge, -7) == (1, 3 * (huge // 2) - 5, b""))
    cold = Runs(2, lambda s: (1 - s, 1, b"x"), limit=1)
    _require(cold.run(0, 31) == (1, 31, b"x" * 31) and cold.work.rows == 0)

    # A reply can alias the immutable cached block. Retain it across growth.
    hot = Runs(1, lambda s: (s, -3, b"ab"))
    old = hot.run(0, 8)
    _require(hot.run(0, 17) == (0, -51, b"ab" * 17))
    _require(hot.work.grows == 2 and old == (0, -24, b"ab" * 8))
    print("ok", graphs, "graphs,", variants, "label variants,", requests,
          "enumerated requests, plus boundary checks")


if __name__ == "__main__":
    check()
