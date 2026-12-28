"""Usage: python3 -B -bb check.py path/to/trial.py (trusted module only)."""

import importlib.util
from itertools import chain, groupby, product
from random import Random
import sys

from competitor import _anchors, competitor


def wrap(rows):
    # Gift wrapping. Choose the furthest maximizer of slope at every step.
    corners = []
    x = 0
    while x < len(rows):
        corners.append((x, rows[x]))
        best = x + 1
        for j in range(best + 1, len(rows)):
            if (rows[j] - rows[x]) * (best - x) >= (rows[best] - rows[x]) * (j - x):
                best = j
        x = best
    return tuple(corners)


def reference(payload):
    kind, config, initial, batches = payload
    rows = list(initial)
    out = []
    for batch in chain(((),), batches):
        for i, new in batch:
            rows[i] = new
        if kind == "profile":
            answer = wrap(rows)
        elif kind == "schedule":
            ready = [0] * config
            for v, incoming in groupby(rows, lambda e: e[0]):
                ready[v] = max(ready[u] + d for _, u, d in incoming)
            answer = tuple(ready)
        elif kind == "search":
            term, limit = config
            all_hits = [(i, row.index(term)) for i, row in enumerate(rows) if term in row]
            answer = tuple(all_hits[:limit])
        else:
            raise ValueError(kind)
        out.append(answer)
    return tuple(out)


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for value, want in zip(actual, expected):
            exact(value, want)
    else:
        assert type(expected) is int and actual == expected


def compare(subject, payload):
    want = reference(payload)
    held = competitor(payload)
    exact(held, want)
    for method in (subject.direct, subject.strong, subject.optimized):
        exact(method(payload), want)
    cut = len(payload[3]) // 2
    exact(competitor((*payload[:3], payload[3][:cut])), want[:cut + 1])
    exact(held, want)
    return want


def search_counts(subject, payload, expected):
    # Separate shadow replay after the plain-bytes checks. Only count find calls.
    calls = 0

    class Counted(bytes):
        def find(self, *args):
            nonlocal calls
            calls += 1
            return super().find(*args)

    kind, config, initial, batches = payload
    revisions = tuple(tuple((i, Counted(row)) for i, row in batch) for batch in batches)
    traced = (kind, config, tuple(map(Counted, initial)), revisions)
    result = []
    for method in (subject.direct, subject.strong, subject.optimized, competitor):
        calls = 0
        exact(method(traced), expected)
        result.append(calls)
    assert result[-1] <= len(initial) + sum(map(len, batches))
    return tuple(result)


def crafted():
    # Small terrain with plateaus, buried samples, repeated writes and lower peaks.
    for size in range(6):
        for h in product((-1, 0, 1), repeat=size):
            up = tuple(((i, 3),) for i in range(size))
            down = tuple((i, -3) for i in reversed(range(size)))
            yield "profile", None, h, up + (down, (), tuple(enumerate(h)))
    yield "profile", None, (8, 3, 2, 2, 11, 0, 4, 8), (
        ((1, 9), (3, 10)), ((4, 0), (1, 3)), ((5, 8), (6, 9), (5, -1)))
    # Collinear records cease to be witnesses after the first hull pass.
    ramp = tuple(2 * i for i in range(41))
    yield "profile", None, ramp, tuple(((i, 2*i - 1),) for i in range(1, 40))
    yield "profile", None, (0, 10, 2, 5, 80, -1), (
        ((1, -50), (3, 10)), ((2, 25), (3, 20)), ((4, -120),))
    yield "schedule", 0, (), ((), ())
    # Replacing a tight edge need not matter when another one stays tight.
    tied = ((1, 0, 6), (1, 0, 6)) + tuple((i, i-1, 1) for i in range(2, 32))
    yield "schedule", 32, tied, (((0, (1, 0, 3)),), ((0, (1, 0, 6)),)) * 4
    yield "schedule", 7, ((1, 0, 5), (2, 0, 5), (3, 1, 2), (3, 2, 2),
                           (4, 2, 6), (5, 3, 1), (5, 4, 0)), (
        ((2, (3, 0, 7)), (3, (3, 2, 1))), ((3, (3, 2, 2)), (2, (3, 0, 0))),
        ((4, (4, 2, 0)), (1, (2, 0, 9)), (1, (2, 0, 3))), ())
    yield "search", (b"!", 2), (b"!", b"", b"..!", b"..", b"!", b""), (
        ((1, b"!"), (0, b"_!")), ((5, b"!!"), (0, b"")),
        ((2, b""), (1, b"")), ((3, b"!"), (3, b""), (4, b"")))
    yield "search", (b"", 3), (), ((),)


def mixed(seed):
    r = Random(seed)
    lines = (b"", b"\0", b"..", b"\0.", b"aa", b"aaaa", b"a\0.a")
    for _ in range(8):
        n = r.randrange(9, 34)
        heights = tuple(r.randrange(-8, 10) for _ in range(n))
        docs = tuple(r.choice(lines) for _ in range(n))
        edges = tuple((v, r.randrange(v), r.randrange(7)) for v in range(1, n)
                      for _ in range(r.randrange(5)))
        terrain, schedule, text = [], [], []
        for _ in range(15):
            k = r.randrange(8)
            terrain.append(tuple((r.randrange(n), r.randrange(-11, 12)) for _ in range(k)))
            text.append(tuple((r.randrange(n), r.choice(lines)) for _ in range(k)))
            edits = []
            for _ in range(k if edges else 0):
                i = r.randrange(len(edges))
                v = edges[i][0]
                edits.append((i, (v, r.randrange(v), r.randrange(8))))
            schedule.append(tuple(edits))
        yield "profile", None, heights, tuple(terrain)
        yield "schedule", n, edges, tuple(schedule)
        for needle, limit in ((b"aa", 0), (b"", 1), (b"\0.", 2), (b"aa", n + 1)):
            yield "search", (needle, limit), docs, tuple(text)


def transition_checks():
    # Every ordered pair of four-point profiles, including a return trip
    # exercising changed guards even after the original heights are restored.
    profiles = tuple(product((-1, 0, 1), repeat=4))
    for start in profiles:
        batches = []
        for end in profiles:
            changed = tuple((i, y) for i, y in enumerate(end) if y != start[i])
            revert = tuple((i, start[i]) for i, _ in changed)
            batches.extend((changed, revert))
        job = ("profile", None, start, tuple(batches))
        exact(competitor(job), reference(job))
    print("Verified", len(profiles)**2, "four-point transitions and their reversals.")


def check(subject):
    print("Search find calls in order: direct, strong, optimized, competitor")
    total = 0
    saved = []
    for seed in (1, 2):
        for name, payload in subject.cases(seed).items():
            expected = compare(subject, payload)
            saved.append((competitor(payload), expected))
            total += 1
            if payload[0] == "search":
                print(seed, name, search_counts(subject, payload, expected))
            if payload[0] == "profile":
                print(seed, "initial anchors", len(_anchors(payload[2])[0]), "of", len(payload[2]))
    for payload in chain(crafted(), mixed(1), mixed(2)):
        compare(subject, payload)
        total += 1
    for answer, expected in saved:
        exact(answer, expected)
    print("Passed", total, "jobs with full ordered typed answers and prefixes.")
    transition_checks()


if __name__ == "__main__":
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit("Run python3 -B -bb check.py path/to/trial.py")
    spec = importlib.util.spec_from_file_location("trial_subject", sys.argv[1])
    subject = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(subject)
    check(subject)
