"""Small, deterministic direct comparisons for the stream loop."""

from random import Random

import kernel


BIG = (1 << 320) + 99
FIELDS = dict(branch=0, left=-BIG, right=41, factor=3, other=7)


def plain(x):
    return x * x - 11 * x + 5


def watched(x, read):
    if x % 5 == 0:
        return plain(x)
    if (x + read("branch")) % 2:
        y = read("left") + read("left")
        if y < 0:
            y *= read("factor")
    else:
        y = read("right")
    return plain(x) + y


def project(raw):
    return raw // 7 % 13 - 6


def direct(score, post, fields, xs, k):
    if fields is None:
        vals = tuple(post(score(x)) for x in xs)
    else:
        vals = tuple(post(score(x, fields.__getitem__)) for x in xs)
    if k is None:
        return vals
    return tuple(sorted(range(len(xs)), key=lambda i: (-vals[i], i))[:k])


def bounds(stream, fields, cap):
    t = stream.values
    assert t.fields == fields and len(t) <= cap and len(t.projected) <= cap
    assert set(t.hot) <= t.keys() and t.retained <= t.keys()
    assert set(t.deps) <= t.keys() and t.current is None and not t.trace
    for group in t.users.values():
        assert group <= t.keys()
        for x in group:
            assert any(g is group for g in t.deps[x])
    for x, deps in t.deps.items():
        assert all(x in g for g in deps)
    if stream.previous is not None:
        assert len(stream.previous) <= cap and len(stream.answer) <= cap
        assert set(stream.previous) <= t.keys()
    else:
        assert stream.answer is None
    if cap == 0:
        assert t.marks is None and stream.previous is None


def run(score, post, initial, cap, k, frames):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, cap)
    assert supplied == fields
    if supplied is not None:
        supplied.clear()
    saved = []
    count = 0
    for xs, changes in frames:
        before = tuple(list(xs)), changes.copy()
        if fields is not None:
            fields.update(changes)
        truth = direct(score, post, fields, xs, k)
        answer = stream.apply(xs, changes)
        assert (xs, changes) == before
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == truth, (cap, k, xs, changes, truth, answer)
        bounds(stream, fields, cap)
        saved.append((answer, truth))
        count += len(xs)
    for answer, truth in saved:
        assert answer == truth
    return count


def hand():
    def score(x, read):
        return x + read("a" if read("which") else "b")

    def post(v):
        return v // 2

    frames = (
        ((2, 7, 7, 8), {}),
        ((8, 7, 2, 7), {"which": 1, "b": 100}),
        ((8, 7, 2, 7), {"b": -10, "a": 1}),
        ((8, 7, 2, 7), {"which": 0}),
    )
    initial = dict(which=0, a=4, b=1)
    expected = ((1, 4, 4, 4), (6, 5, 3, 5), (4, 4, 1, 4), (-1, -2, -4, -2))
    ranks = ((1, 2), (0, 1), (0, 1), (0, 1))
    for k, results in ((None, expected), (2, ranks)):
        stream = kernel.make(score, post, initial, k, 4)
        assert tuple(stream.apply(*f) for f in frames) == results
    return 32


def mixed(seed, watched_mode, k):
    rng = Random(seed)
    keys = list(range(-12, 15)) + [BIG, -BIG, (1 << 61) - 1, 0]
    fields = FIELDS.copy()
    previous = ()
    out = []
    for step in range(20):
        edits = {}
        if watched_mode:
            if step % 6 == 2:
                edits = {name: rng.choice(keys) for name in fields}
            elif step % 6 == 3:
                edits = fields.copy()
            elif step % 6 == 4:
                edits = {"branch": 1 - fields["branch"]}
            elif step % 6 == 5:
                edits = {rng.choice(tuple(fields)): rng.choice(keys)}
            fields.update(edits)
        if step % 10 == 0 and k is None:
            xs = ()
        elif step % 6 == 3 or step % 6 == 4:
            xs = previous
        elif step % 6 == 5:
            xs = tuple(reversed(previous))
        else:
            xs = tuple(rng.choices(keys, k=rng.randint(k or 0, 37)))
        previous = xs
        out.append((xs, edits))
    return out


def patterns(watch):
    start = tuple(range(-34, 62))
    slide = start[3:] + (BIG, -BIG, 0)
    backwards = (77, -3, -7, 4) + slide[:92]
    truncated = backwards[11:]
    near = truncated[:50] + (123,) + truncated[51:]
    repeated = (9, -4, 9, 2, -4, 0, 1) * 12 + (9, -4)
    dup = (24, 27, 25) + start[3:]
    rows = [start, slide, backwards, truncated, near, near,
            near[15:79], start, (1,) * 72, repeated, repeated[:-1] + (81,),
            (0, 0, 1, -2, BIG) * 15, (4, 3) * 37, (4, 3) * 37,
            dup, dup[3:] + (78, 79, 80)]
    edits = {1: {"other": 12}, 3: {"factor": 3}, 5: {"left": 8},
             6: {"left": -8, "branch": 1}, 13: {"branch": 0}}
    return [(row, edits.get(i, {}) if watch else {}) for i, row in enumerate(rows)]


def sweeps():
    # Count compulsory source evaluations from membership at frame entry.
    c = 32
    core = (-7, -8, -9)
    stream = kernel.make(plain, project, None, None, c)
    fifo = {}
    misses = fifo_misses = 0
    for i in range(6):
        start = 100 + 80 * i
        for row in (core, tuple(range(start, start + 80))):
            if row == core:
                misses += sum(x not in stream.values for x in core)
                fifo_misses += sum(x not in fifo for x in core)
            for x in row:
                if x not in fifo:
                    if len(fifo) == c:
                        del fifo[next(iter(fifo))]
                    fifo[x] = None
            assert stream.apply(row, {}) == direct(plain, project, None, row, None)
            bounds(stream, None, c)
    assert (misses, fifo_misses) == (6, 18)
    return 6 * (80 + len(core))


def main():
    count = hand() + sweeps()
    for seed in (1, 2):
        for score, initial in ((plain, None), (watched, FIELDS)):
            for k in (None, 1, 5):
                frames = mixed(seed, initial is not None, k)
                for capacity in (0, 1, 7, 32, 1 << 80):
                    count += run(score, project, initial, capacity, k, frames)
    for score, initial in ((plain, None), (watched, FIELDS)):
        frames = patterns(initial is not None)
        for k in (None, 1, 5, 64):
            for cap in (0, 96, 128):
                count += run(score, project, initial, cap, k, frames)
    for k in (None, 7):
        count += run(lambda x, read: -x, lambda y: y * BIG, {}, 128, k, patterns(False))
        count += run(plain, lambda y: 3, None, 96, k, patterns(False))
    assert count < 80000


if __name__ == "__main__":
    main()
