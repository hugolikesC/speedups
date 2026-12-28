"""Independent references, certificate checks and immutable-history tests."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random


def load():
    spec = spec_from_file_location("standalone_trial", Path(__file__).resolve().with_name("trial.py"))
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    return trial


def restricted(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            restricted(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bool, bytes) or value is None


def reference(kind, config, rows):
    if kind == "profile":
        # Walk the farthest point of maximum slope from each vertex.
        hull = []
        i = 0
        while i < len(rows):
            hull.append((i, rows[i]))
            j = i + 1
            for k in range(j + 1, len(rows)):
                if (rows[k] - rows[i]) * (j - i) >= (rows[j] - rows[i]) * (k - i):
                    j = k
            i = j
        return tuple(hull)
    if kind == "schedule":
        pred = [[] for _ in range(config)]
        for v, u, lag in rows:
            assert 0 <= u < v < config
            pred[v].append((u, lag))
        times = []
        for incoming in pred:
            times.append(max((times[u] + w for u, w in incoming), default=0))
        return tuple(times)
    assert kind == "search"
    term, limit = config
    offsets = ((i, len(row.partition(term)[0]) if term else 0)
               for i, row in enumerate(rows) if term in row)
    return tuple(offsets)[:limit]


def verify(m, payload):
    kind, config, initial, batches = payload
    rows = list(initial)
    expected = [reference(kind, config, rows)]
    predicate, repair = m._METHODS[kind][1:3]
    for batch in batches:
        # Test each predicate on the actual intermediate list, even when
        # several writes affect one slot or an implementation has switched.
        before = expected[-1]
        for i, new in batch:
            old = rows[i]
            if kind == "schedule":
                assert new[0] == old[0]
            accepts = predicate(config, before, i, old, new)
            rows[i] = new
            after = reference(kind, config, rows)
            assert not accepts or after == before
            if not accepts:
                assert repair(config, rows, before, i) == after
            before = after
        expected.append(before)
    want = tuple(expected)
    saved = []
    for fn in (m.optimized, m.direct, m.strong, m.optimized):
        answer = fn(payload)
        restricted(answer)
        assert answer == want, (kind, fn.__name__)
        saved.append(answer)
    assert all(reply == want for reply in saved)
    return want


def examples(m):
    labels = m.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    previous = {}
    for seed in (1, 2):
        samples = m.cases(seed)
        assert type(samples) is dict and tuple(samples) == ("first", "second", "third", "adverse")
        assert samples == m.cases(seed)
        for name, payload in samples.items():
            restricted(payload)
            answer = verify(m, payload)
            assert max(len(repr(payload)), len(repr(answer))) < 1024 * 1024
            if name in previous:
                assert previous[name][0] != payload and previous[name][1] != answer
            previous[name] = payload, answer
    assert all(m.optimized(p) == expected for p, expected in previous.values())
    print("PASS  four complete jobs on both seeds, shapes, order and retained replies")


def random_inputs(m):
    count = 0
    for seed in (1, 2):
        rng = Random(seed)
        for n in (0, 1, 2, 7, 8, 15, 16, 17, 31, 32, 33, 65):
            points = tuple(rng.randrange(-1000, 1001) for _ in range(n))
            edges = tuple((v, rng.randrange(v), rng.randrange(12))
                          for v in range(1, n + 1) for _ in range(rng.randrange(5)))
            lines = tuple(rng.randbytes(rng.randrange(13)) for _ in range(n))
            for kind, config, rows in (("profile", None, points),
                                       ("schedule", n + 1, edges),
                                       ("search", (b"\0", 1), lines),
                                       ("search", (b"", 4), lines),
                                       ("search", (b"ab", 0), lines),
                                       ("search", (b"ab", n + 2), lines)):
                batches = []
                for k in (0, 1, 2, 1, 4, 3, 1, 9, 0, 1):
                    writes = []
                    for _ in range(k if rows else 0):
                        i = rng.choice((0, len(rows) - 1, rng.randrange(len(rows))))
                        if kind == "profile":
                            new = rng.randrange(-1024, 1024)
                        elif kind == "schedule":
                            v = rows[i][0]
                            new = (v, rng.randrange(v), rng.randrange(15))
                        else:
                            new = rng.randbytes(rng.randrange(12)) + rng.choice((b"ab", b"\0", b""))
                        writes.append((i, new))
                    batches.append(tuple(writes))
                verify(m, (kind, config, rows, tuple(batches)))
                count += 1
    print("PASS", count, "additional jobs with sparse and dense edits")


def boundary_cases(m):
    probes = 0
    for h in product(range(3), repeat=5):
        answer = reference("profile", None, h)
        for i, y in product(range(5), range(3)):
            after = reference("profile", None, h[:i] + (y,) + h[i + 1:])
            assert m._below(None, answer, i, h[i], y) == (after == answer)
            if after != answer:
                assert m._repair_profile(None, h[:i] + (y,) + h[i + 1:], answer, i) == after
            probes += 1
    # Each of two tight edges can be redundant in isolation.
    ties = ((1, 0, 10),) * 2 + ((1, 0, 2),) * 14
    decrease = ((0, (1, 0, 9)), (1, (1, 0, 9)))
    result = verify(m, ("schedule", 2, ties, (decrease,)))
    assert result == ((0, 10), (0, 9))
    base = (b"head", b"a!", b"b!", b"c!") + (b"body",) * 28
    changes = (((0, b"!"), (0, b"head")), ((1, b"--"),), ((2, b"--"),),
               ((3, b"--"),), ((1, b"!!"), (0, b"late!")))
    job = ("search", (b"!", 2), base, changes)
    replies = verify(m, job)
    for j in range(len(changes) + 1):
        assert m.optimized(job[:3] + (changes[:j],)) == replies[:j + 1]
    print("PASS", probes, "height substitutions, tied edges, reversions and prefixes")


def exposed(m):
    # One change passes against the old answer but becomes visible after
    # the other change. The repair must use both new values in either order.
    tests = (
        ("profile", None, (0,) * 8 + (100,) + (0,) * 8, ((8, -20), (5, 30))),
        ("schedule", 2, ((1, 0, 10),) + ((1, 0, 2),) * 15,
         ((0, (1, 0, 4)), (1, (1, 0, 7)))),
        ("search", (b"x", 2), (b"x", b"x") + (b"",) * 14,
         ((0, b""), (11, b"yx"))),
    )
    for kind, config, rows, batch in tests:
        history = verify(m, (kind, config, rows, (batch,)))
        assert history[0] != history[1]
        assert verify(m, (kind, config, rows, (batch[::-1],))) == history
    print("PASS  newly exposed inputs in both write orders")


def pairs(m):
    # Three variable slots in sixteen rows keep two writes inside the
    # sparse rule. Enumerate both write orders and same-slot overwrites.
    count = 0
    for kind, config, values, tail in (
            ("profile", None, (0, 1, 2), (0,) * 13),
            ("schedule", 2, ((1, 0, 0), (1, 0, 1), (1, 0, 2)), ((1, 0, 0),) * 13),
            ("search", (b"x", 2), (b"", b"x", b"yx"), (b"",) * 12 + (b"x",))):
        writes = tuple(product(range(3), values))
        for prefix in product(values, repeat=3):
            rows = prefix + tail
            initial = reference(kind, config, rows)
            for batch in product(writes, repeat=2):
                updated = list(rows)
                for i, new in batch:
                    updated[i] = new
                want = initial, reference(kind, config, updated)
                job = kind, config, rows, (batch,)
                assert m.optimized(job) == want == m.strong(job) == m.direct(job)
                count += 1
    print("PASS", count, "two-write jobs including simultaneous exceptions")


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    m = load()
    examples(m)
    random_inputs(m)
    boundary_cases(m)
    exposed(m)
    pairs(m)


if __name__ == "__main__":
    main()
