"""Differential checks for the byte projection jobs."""

from itertools import product

import trial


def reference(job):
    tag, *args = job
    if tag == "streams":
        w, n, src = args
        streams = [bytearray() for _ in range(n)]
        for index, offset in enumerate(range(0, len(src), w)):
            streams[index % n].extend(src[offset:offset + w])
        return tuple(map(bytes, streams))
    if tag == "glyphs":
        w, h, cols, ids, src = args
        out = []
        for glyph in ids:
            grid_y, grid_x = divmod(glyph, cols)
            shape = bytearray()
            for row in range(grid_y * h, (grid_y + 1) * h):
                index = (row * cols + grid_x) * w
                shape.extend(src[index:index + w])
            out.append(bytes(shape))
        return tuple(out)
    if tag == "rings":
        w, pivot, banks = args
        out = []
        for bank in banks:
            records = [bank[i:i + w] for i in range(0, len(bank), w)]
            out.append(b"".join(reversed(records[pivot:] + records[:pivot])))
        return tuple(out)
    assert tag == "mesh"
    w, pitch, indices, frames = args
    return tuple(bytes(src[i * pitch + j] for i in indices for j in range(w))
                 for src in frames)


def verify(job):
    expected = reference(job)
    for run in (trial.optimized, trial.strong, trial.direct):
        result = run(job)
        assert type(result) is tuple and all(type(p) is bytes for p in result)
        assert result == expected, (job[0], run.__name__)
    return result


def valid(value, depth=0):
    if type(value) is tuple:
        return depth < 12 and all(valid(v, depth + 1) for v in value)
    if type(value) is int:
        return value.bit_length() <= 256
    if type(value) is str:
        return value.isascii()
    return type(value) is bytes or value is None or type(value) is bool


def check_samples():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and 0 < len(s) <= 80 and s.isascii() for s in labels)
    prior = {}
    saved = []
    for seed in (1, 2):
        samples = trial.cases(seed)
        assert tuple(samples) == ("first", "second", "third", "adverse")
        assert len(repr(samples)) < 2**20
        for name, job in samples.items():
            assert valid(job) and job != prior.get(name)
            expected = verify(job)
            assert valid(expected) and len(repr(expected)) < 2**20
            saved.append((trial.optimized(job), expected))
            prior[name] = job
            print(seed, name, len(expected), "outputs,", sum(map(len, expected)), "bytes")
        assert samples == trial.cases(seed)
    assert all(answer == expected for answer, expected in saved)


def check_variants():
    src = bytes(range(240))
    for w in (1, 2, 3, 5):
        for n in (0, 1, 2, 3, 4, 9):
            for stations in (1, 2, 5):
                verify(("streams", w, stations, src[:w * stations * n]))
            for pivot in range(max(1, n)):
                block = src[:n * w]
                verify(("rings", w, pivot, (block, block[::-1])))
            if n:
                verify(("glyphs", w, n, 2, (3, 2, 0, 3), src[:4 * n * w]))
        for pitch in (w, w + 1, 3 * w):
            for ids in ((), (3,), (1, 0), (2, 0, 1), (3,) * 7,
                        (5, 4, 3, 2, 1, 0), (8, 6, 4, 2, 0), (0, 2, 4, 6),
                        (1, 3, 3, 2, 5), (0, 1, 3, 2, 4)):
                verify(("mesh", w, pitch, ids, (src, src[::-1])))
    verify(("rings", 1, 0, ()))
    verify(("glyphs", 2, 4, 3, (), b""))
    verify(("mesh", 3, 6, (), ()))


def check_spans():
    choices = tuple((i, j) for i in range(4) for j in range(i, 4))
    for spans in product(choices, repeat=4):
        got = trial.prepare(spans)(b"abc")
        assert got == b"".join(b"abc"[a:b] for a, b in spans)
    for width, step in product((1, 2, 3, 4), (-8, -3, -1, 0, 1, 3, 8)):
        starts = [1 + abs(step) * i for i in range(8)]
        spans = tuple((i, i + width) for i in (starts[::-1] if step < 0 else starts))
        plan = trial.prepare(spans)
        for src in (bytes(range(80)), bytes(reversed(range(80)))):
            assert plan(src) == bytes(src[i] for a, b in spans for i in range(a, b))
    assert trial.prepare(())(b"") == b""


if __name__ == "__main__":
    check_samples()
    check_variants()
    check_spans()
    print("OK")
