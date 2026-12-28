"""Independent exact oracles, finite proof checks and ordered online histories."""

from itertools import product
from random import Random

import trial


def profile(heights):
    # From each vertex take the furthest remaining point of maximum slope.
    vertices = []
    i, n = 0, len(heights)
    while i < n:
        vertices.append((i, heights[i]))
        best = i + 1
        for j in range(i+2, n):
            if ((heights[j]-heights[i])*(best-i) >=
                    (heights[best]-heights[i])*(j-i)):
                best = j
        i = best
    return tuple(vertices)


def travel(rows):
    # Simultaneous relaxation by path length, including zero-cost links.
    n = len(rows)
    d = [0] + [sum(row[0] for row in rows) + 1] * (n-1)
    for _ in range(n-1):
        old = d.copy()
        for i in range(1, n):
            a, b, c = rows[i]
            d[i] = min(a + old[i-1], b + old[(i+1) % n], c + old[(i-3) % n])
        if d == old:
            break
    return tuple(d)


def wrap(words):
    ends = []
    start = 0
    while start < len(words):
        end = start + 1
        while end < len(words) and sum(words[start:end+1]) + end-start <= 72:
            end += 1
        ends.append(end)
        start = end
    return tuple(ends)


def rank(values):
    return tuple(i for _, i in sorted((x, i) for i, x in enumerate(values)))


ORACLES = {"profile": profile, "travel": travel, "wrap": wrap, "rank": rank}


def plain(value, level=0):
    assert level <= 12
    if type(value) is tuple:
        for child in value:
            plain(child, level+1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bytes, bool)


def verify(payload, *, issued=False):
    name, start, patches = payload
    oracle = ORACLES[name]
    plain(payload)
    original = repr(payload)
    assert len(original) < 1 << 20
    rows = list(start)
    history = [oracle(rows)]
    for edits in patches:
        for i, record in edits:
            if issued:
                assert rows[i] != record
            rows[i] = record
        history.append(oracle(rows))
    expected = tuple(history)
    results = []
    for run in (trial.strong, trial.optimized, trial.direct):
        got = run(payload)
        plain(got)
        assert got == expected and len(repr(got)) < 1 << 20
        if issued:
            for stop in (0, 1, len(patches)//2):
                assert run((name, start, patches[:stop])) == expected[:stop+1]
        results.append(got)
    assert repr(payload) == original
    assert expected == results[0] == results[1] == results[2]
    return results[0], results[1]


def finite(name, alphabet, n):
    # Try certificates without the density guard even on the smallest inputs.
    solve, valid, repair = trial._RULES[name]
    oracle = ORACLES[name]
    samples = [(x, oracle(x)) for x in product(alphabet, repeat=n)]
    for start, old in samples:
        assert solve(start) == old
        for end, want in samples:
            edits = tuple((i, y) for i, y in enumerate(end) if start[i] != y)
            failed = [p for p in edits if not valid(end, old, p[0])]
            if not failed:
                assert want == old
            elif repair:
                assert repair(end, old, failed) == want
            if name != "travel" or all(min(x) > 0 for i, x in edits):
                assert bool(failed) == (old != want)
            job = name, start, (edits,)
            assert trial.optimized(job) == trial.strong(job) == (old, want)
    return len(samples)**2


def traps():
    # A formerly hidden point on the old chord becomes a vertex after a drop.
    heights = (8,) * 8 + (16,) + (8,) * 8
    _, history = verify(("profile", heights, (((1, 9), (8, 7)), ((1, 8),))))
    assert (1, 9) in history[1] and history[2] == ((0, 8), (16, 8))
    # Falling adjacent vertices expose overlapping spans and an end interval.
    roof = tuple(2000-x*x-(36 if x % 10 else 0) for x in range(81))
    edits = ((30, roof[30]-40), (40, roof[40]-40),
             (35, roof[35]+4), (-1, roof[-1]-50))
    _, history = verify(("profile", roof, (edits, tuple(reversed(edits)))))
    assert (35, roof[35]+4) not in history[0] and (35, roof[35]+4) in history[1]
    # A dense revision can trigger fallback even if every condition still holds.
    harmless = tuple((i, roof[i]-1) for i in range(1, 10))
    _, history = verify(("profile", roof, (harmless,)))
    assert history[0] == history[1] and history[0] is not history[1]
    # Each edit separately keeps the order. The final tie changes it.
    queue = (20, 10) + tuple(range(30, 48))
    _, history = verify(("rank", queue, (((0, 15), (1, 15)),)))
    assert history[0][:2] == (1, 0) and history[1][:2] == (0, 1)
    # Two reductions together pull the next word onto the first line.
    words = (35, 35, 2) + (72,) * 17
    _, history = verify(("wrap", words, (((2, 1), (0, 34)),)))
    assert history[0][0] == 2 and history[1][0] == 3
    verify(("wrap", (70, 2), (((1, 1),), ((-1, 2), (1, 1)), ())))
    # A passing local edit can lie inside the region visited by a repair.
    segment = (35, 35, 2, 30) + (60,) * 20
    _, history = verify(("wrap", segment, (((0, 40), (2, 3)),)))
    assert history[0][:2] == (2, 4) and history[1][:2] == (1, 4)
    # A zero-cost cycle satisfies all old equations but has lost its exit.
    links = ((1, 1, 1), (2, 1, 1)) + ((1, 1, 1),) * 18
    patch = ((1, (8, 0, 8)), (2, (0, 8, 8)))
    _, history = verify(("travel", links, (patch,)))
    old = history[0]
    for i, (a, b, c) in patch:
        assert old[i] == min(a + old[i-1], b + old[i+1], c + old[i-3])
    assert old[1:3] == (2, 2) and history[1][1:3] == (8, 8)
    # A safe indirect zero step is deliberately declined.
    free = ((0, 5, 16),) * 20
    _, history = verify(("travel", free, (((2, (0, 6, 16)),),)))
    assert history[0] == history[1] and history[0] is not history[1]


def varied(seed):
    r = Random(seed)
    count = 0
    for name, draw in (
        ("profile", lambda: r.randrange(-20, 21)),
        ("travel", lambda: tuple(r.randrange(7) for _ in range(3))),
        ("wrap", lambda: r.randrange(1, 73)),
        ("rank", lambda: r.randrange(-6, 7)),
    ):
        if name != "travel":
            verify((name, (), ((), ())))
        for n in (1, 2, 3, 16, 57, 81):
            rows = tuple(draw() for _ in range(n))
            batches = []
            for j in range(36):
                k = (1, 0, 2, n, 4, 1)[j % 6]
                batch = tuple((r.randrange(-n, n), draw()) for _ in range(k))
                if j % 9 == 0:
                    # Distinct spellings of the same slot, including reversions.
                    batch = ((0, draw()), (-n, draw()), (0, draw()))
                batches.append(batch)
            verify((name, rows, tuple(batches)))
            count += len(batches)
    return count


def examples():
    titles = trial.label()
    assert type(titles) is tuple and len(titles) == len(set(titles)) == 4
    assert all(type(s) is str and 0 < len(s) <= 80 and s.isascii() for s in titles)
    prior = {}
    print("seed   task      revisions  answers changed  old tuple reused by strong / optimized")
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for key, job in jobs.items():
            strong, opt = verify(job, issued=True)
            if key in prior:
                assert prior[key][0] != job and prior[key][1] != opt
            prior[key] = (job, opt)
            changed = sum(x != y for x, y in zip(opt, opt[1:]))
            reuse = [sum(x is y for x, y in zip(out, out[1:])) for out in (strong, opt)]
            print(f"{seed:4}   {key:8}  {len(job[2]):9}  {changed:15}  {reuse[0]:4} / {reuse[1]}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable verification")
    examples()
    traps()
    total = finite("profile", (-1, 0, 2), 4)
    total += finite("travel", ((0, 3, 4), (3, 0, 5), (2, 1, 1)), 4)
    total += finite("wrap", (1, 2, 35, 70), 3)
    total += finite("rank", (-1, 0, 1), 4)
    print(total, "finite input pairs and", varied(1)+varied(2), "varied revisions passed")
