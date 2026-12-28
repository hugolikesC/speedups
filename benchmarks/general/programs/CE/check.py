"""Differential and structural checks for the four jobs."""

from itertools import product

import trial


def _valid(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            _valid(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bytes, bool)


def _compare(payload, expected):
    snapshot = repr(payload)
    assert len(snapshot) < 2**20
    _valid(payload)
    saved = []
    for method in (trial.direct, trial.strong, trial.optimized):
        result = method(payload)
        _valid(result)
        assert result == expected and len(repr(result)) < 2**20
        assert repr(payload) == snapshot
        saved.append((result, repr(result)))
    return saved


def _examples():
    # The first declaration wins, cycles terminate and a missing name is kept.
    graph = (("a", ("b", "c")), ("b", ("a",)), ("a", ("d",)))
    _compare(("dependencies", graph, ("a", "a")), (("a", 0), ("b", 1), ("c", -1)))
    stock = (("a", 3), ("b", 4), ("a", 1))
    _compare(("picking", stock, (("a", 1), ("a", 4), ("a", 1), ("b", 2))),
             ((((0, 1),), 0), (((0, 2), (2, 1)), 1), ((), 1), (((1, 2),), 0)))
    text = (("x", 4), ("y", 5), ("x", 8))
    _compare(("transcript", text, ((0, ("x", "x")), (1, ("x", "y")),
                                   (1, ("x",)), (3, ("x",)), (0, ()))),
             ((4, 8), (), (8,), (), ()))
    for kind in ("dependencies", "picking", "transcript"):
        _compare((kind, (), ()), ())
    _compare(("picking", (), ((2, 3),)), (((), 3),))


def _successors():
    # Include starts inside gaps, backward seeks, repeated misses and empty tails.
    for n in range(5):
        for keys in product((0, 1), repeat=n):
            rows = tuple((key, i) for i, key in enumerate(keys))
            questions = tuple(product((0, 1, 2), range(n + 1)))
            for history in product(questions, repeat=3):
                index = trial._Prefix(rows)
                scanned = fresh = 0
                for key, start in history:
                    expected = next((i for i in range(start, n) if keys[i] == key), -1)
                    stop = n if expected < 0 else expected + 1
                    scanned += stop - start
                    fresh += max(0, stop - max(start, fresh))
                    assert index.find(key, start) == expected
                    assert index.ready <= index.funded == fresh <= min(n, scanned)
                for key in (0, 1):
                    places = [i for i in range(index.ready) if keys[i] == key]
                    assert index.positions.get(key, []) == places

    # Two cheap late hits must not force a full index.
    index = trial._Prefix(((1,),) * 512)
    assert index.find(1, 511) == index.find(1, 511) == 511
    assert index.funded == 2 and index.ready == 0
    # One deep miss with later front hits needs only a one-row index.
    index = trial._Prefix(((1,),) * 512)
    assert index.find(0, 0) == -1
    assert index.find(1, 0) == index.find(1, 0) == 0
    assert index.funded == 512 and index.ready == 1


def _counts(payload, expected):
    rows = payload[1]
    index = trial._Prefix(rows)
    searches = scanned = fresh = probes = bisections = 0

    def observe(key, start):
        nonlocal searches, scanned, fresh, probes, bisections
        if start < index.ready:
            probes += 1
            hits = index.positions.get(key)
            if hits and hits[0] < start <= hits[-1]:
                bisections += 1
        i = index.find(key, start)
        assert i == trial._scan(rows, key, start)
        searches += 1
        stop = len(rows) if i < 0 else i + 1
        scanned += stop - start
        fresh += max(0, stop - max(fresh, start))
        return i

    assert trial._job(payload, observe) == expected
    assert index.ready <= index.funded == fresh <= min(len(rows), scanned)
    return searches, scanned, len(rows), fresh, index.ready, probes, bisections


def check():
    _examples()
    _successors()
    titles = trial.label()
    assert type(titles) is tuple and len(set(titles)) == len(titles) == 4
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in titles)
    saved = []
    previous = {}
    print("seed case searches direct_rows full_index_rows fresh_rows indexed_rows probes bisections")
    for seed in (1, 2):
        samples = trial.cases(seed)
        assert type(samples) is dict and tuple(samples) == ("first", "second", "third", "adverse")
        assert samples == trial.cases(seed)
        for name, payload in samples.items():
            assert payload != previous.get(name)
            out = trial.direct(payload)
            saved.extend(_compare(payload, out))
            print(seed, name, *_counts(payload, out))
        previous = samples
    assert all(repr(result) == snapshot for result, snapshot in saved)
    print("Checks passed.")


if __name__ == "__main__":
    check()
