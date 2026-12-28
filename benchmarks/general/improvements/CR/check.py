"""Compare full results. Supply only the two manually reviewed Python modules."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved, _runs, _repair


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _check(name, payload, methods):
    replies = []
    for method in methods:
        result = method(payload)
        if type(result) is not tuple or any(type(part) is not bytes for part in result):
            raise AssertionError((name, method.__name__, "wrong type"))
        if replies and result != replies[0]:
            raise AssertionError((name, method.__name__, "full output mismatch"))
        replies.append(result)
    return replies[-1]


def _data(size, shift=0):
    return bytes((29 * j + j // 23 + shift) % 256 for j in range(size))


def _mesh(width, pitch, ids):
    length = max(ids, default=0) * pitch + width
    source = _data(length)
    return "mesh", width, pitch, ids, (source, _data(length + 3, 7), source)


def _tiny():
    for width in (1, 2, 5):
        for stations, ticks in product((1, 3, 7), (0, 1, 2, 9)):
            yield "streams", width, stations, _data(width * stations * ticks)
        for height, cols in product((0, 1, 2, 6), (1, 3)):
            data = _data(width * height * cols * 3)
            for ids in ((), (0,), (3 * cols - 1, 0, 1, 0), (1,) * 9):
                yield "glyphs", width, height, cols, ids, data
        yield "rings", width, 0, ()
        for capacity in range(8):
            data = _data(width * capacity)
            for pivot in range(capacity + 1):
                yield "rings", width, pivot, (data, data[::-1], data)
    yield "glyphs", 3, 4, 2, (3, 0, 3), _data(49)
    yield "mesh", 4, 8, (1, 0), ()
    for width, pitch in ((1, 1), (2, 4), (3, 2), (4, 5), (3, 0)):
        for length in range(5):
            for ids in product(range(3), repeat=length):
                yield _mesh(width, pitch, ids)


def _boundaries():
    for n in (15, 16, 17, 31, 32, 33, 255, 256, 257, 258, 511, 512, 513):
        straight = tuple(range(n))
        reverse = straight[::-1]
        for width, pitch, order in (
            (1, 3, reverse), (4, 4, straight), (4, 8, reverse), (5, 7, straight),
            (4, 6, tuple(2 * i + 1 for i in reverse)), (3, 2, (2,) * n),
            (2, 4, straight[:1] + (0,) + straight[2:]),
            (2, 4, straight[:-1] + (0,)),
            (4, 5, tuple(17 * i for i in straight)),
        ):
            yield _mesh(width, pitch, order)
    # Multiple affine regions with distinct row offsets and one unaligned gap.
    ids = tuple(range(1, 65, 2)) + (9,) * 16 + tuple(range(64, 0, -2)) + (5,)
    yield _mesh(4, 6, ids)
    yield _mesh(1, 1, tuple(range(64, 0, -1)) + (0,) * 32 + (1, 9))
    # Equal endpoints can hide changes in both descending and constant runs.
    for ids in (tuple(range(700, 0, -1)), (7,) * 700):
        yield _mesh(6, 12, ids[:113] + (35, 4) + ids[115:])
    # Move a pair through every crossing of coarse and fine probe boundaries.
    whole = tuple(range(544))
    for j in range(231, 281):
        changed = whole[:j] + (j + 1, j) + whole[j + 2:]
        yield _mesh(2, 2, changed)
        yield _mesh(3, 6, changed[::-1])


def _summary(label, payload):
    _, width, pitch, ids, frames = payload
    spans = _runs(ids, width, pitch)
    covered = sum(b - a for a, b, _ in spans)
    contiguous = sum(b - a for a, b, d in spans if d * pitch == width)
    repair = len(spans) > 2 and _repair(ids, width, pitch, spans, frames) is not None
    print(f"{label} | {len(ids)} indices, {len(spans)} spans, "
          f"{covered} covered ({contiguous} contiguous), {len(ids) - covered} residual, "
          f"repair={repair}, {len(set(map(id, frames)))} distinct sources for {len(frames)} frames")


def _fragmented():
    # The first two requests can be unrepresentative. Also test extrapolation
    # outside the supplied frame, a reverse stride, and too many replacements.
    spread = tuple(i + (i % 64 == 21) for i in range(384))
    for width, pitch in ((1, 3), (3, 6), (3, 4)):
        for ids in ((30,) + spread[1:], spread[::-1],
                    tuple(max(0, i - 1) for i in spread),
                    spread[:-1] + (3,),
                    tuple(i + (i % 32 in (17, 22)) for i in range(384)),
                    spread[:190] + tuple(i + 7 for i in spread[190:])):
            yield _mesh(width, pitch, ids)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py trial.py competitor.py")
    trial = _load("trial", sys.argv[1])
    rival = _load("rival", sys.argv[2])
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    total = 0
    saved = []
    for seed in (1, 2):
        jobs = trial.cases(seed)
        for key, job in jobs.items():
            name = f"seed {seed} {key}"
            result = _check(name, job, methods)
            total += 1
            saved.append((result, trial.direct(job)))
            if job[0] == "mesh":
                _summary(name, job)
            else:
                print(f"{name} | {len(result)} outputs, {sum(map(len, result))} bytes")
    for generator in (_tiny, _boundaries, _fragmented):
        count = 0
        for count, payload in enumerate(generator(), 1):
            _check((generator.__name__, count), payload, methods)
        print(f"{generator.__name__} | {count} jobs")
        total += count

    # A cyclic shift changes the displacement of an entire suffix.
    rotation = tuple(range(384, 1024)) + tuple(range(384))
    # One duplicated index per 32 entries disturbs half the small windows.
    scattered = tuple(i + (i % 32 == 21) for i in range(1024))
    shifted = (17,) + tuple(i + (i % 64 == 21) for i in range(1, 1024))
    broken = tuple(i + (i % 16 == 7) for i in range(1024))
    for name, pitch, ids in (("rotation", 8, rotation), ("packed changes", 8, scattered),
                             ("strided changes", 16, scattered), ("wrong start", 16, shifted),
                             ("broken", 16, broken)):
        payload = _mesh(8, pitch, ids)
        result = _check(name, payload, methods)
        assert result[0] is result[2]
        _summary(name, payload)
        total += 1
    ids = (17, 0, 4, 17, 8, 4) * 12
    glyphs = ("glyphs", 7, 13, 6, ids, _data(7 * 13 * 6 * 4))
    result = _check("repeated tiles", glyphs, methods)
    assert result[0] is result[3] and result[2] is result[5]
    total += 1
    assert all(old == expected for old, expected in saved)
    print(f"{total} full comparisons passed for all five methods")


if __name__ == "__main__":
    main()
