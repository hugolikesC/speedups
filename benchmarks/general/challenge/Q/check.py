"""Usage: python3 -B check.py path/to/trial.py"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from sys import argv

from competitor import _plan, _totals, competitor


def load(path):
    spec = spec_from_file_location("trial_under_test", Path(path))
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def equal(a, b):
    assert type(a) is type(b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            equal(x, y)
    else:
        assert type(b) in (int, bytes) and a == b


def oracle(payload):
    """Recompute every answer from every current mapped byte."""
    kind, groups, initial, edits = payload
    table = bytearray(initial)

    def answer():
        sums = [sum(g.translate(table)) for g in groups]
        if kind == "image":
            return bytes((2 * s + len(g)) // (2 * len(g)) for s, g in zip(sums, groups))
        if kind == "archive":
            offsets = [0]
            for s in sums:
                blocks, extra = divmod(s + 8, 16)
                offsets.append(offsets[-1] + 16 * (blocks + bool(extra)))
            return tuple(offsets)
        assert kind == "services"
        return tuple(sorted(enumerate(sums), key=lambda pair: (-pair[1], pair[0])))

    result = [answer()]
    for code, value in edits:
        table[code] = value
        result.append(answer())
    return tuple(result)


def verify(target, payload):
    expected = oracle(payload)
    saved = competitor(payload)
    equal(saved, expected)
    for fn in (target.strong, target.direct, target.optimized):
        equal(fn(payload), expected)
    kind, groups, initial, edits = payload
    equal(competitor((kind, groups, initial, iter(edits))), expected)
    for n in (0, 1, 31, 32, 33):
        if n < len(edits):
            equal(competitor((kind, groups, initial, edits[:n])), expected[:n + 1])
    equal(saved, expected)
    return saved, expected


def extra():
    zero = bytes(256)
    ones = bytes([1]) * 256
    full = b"\xff" * 256
    swap = ((0, 255), (1, 255), (0, 0), (0, 0), (1, 0), (2, 11), (2, 0))
    yield "image", (), zero, swap
    yield "archive", (), ones, ((1, 4),)
    yield "services", (), zero, ((2, 1),)
    yield "image", (b"\0", b"\0\1", b"\1\0\0", bytes(258)), full, swap
    for n in (1, 2, 3, 4, 7, 8, 13, 31, 64, 65, 255, 256, 257, 1023, 1024, 1025):
        groups = tuple(b"\1" * k + bytes(n - k)
                       for k in (0, n // 2, (n + 1) // 2, n - 1, n))
        yield "image", groups, full, swap
    sizes = (0, 1, 8, 9, 24, 25, 255, 256, 257, 4095, 4096)
    yield "archive", tuple(map(bytes, sizes)), bytes([16]) * 256, ((0, 1), (0, 255), (0, 1))
    yield "services", tuple(map(bytes, (0, 255, 256, 65520, 65521, 65521))), ones, (
        (0, 0), (0, 0), (0, 1), (1, 0), (1, 1))
    yield "services", (b"", b"A", b"A", b"B"), zero, ()
    groups = (bytes(range(256)), bytes(reversed(range(256))), bytes(256), full)
    edits = tuple((i, 1) for i in range(256)) + tuple((i, 0) for i in reversed(range(256)))
    yield "services", groups, zero, edits
    yield "image", groups, zero, edits
    yield "archive", groups, ones, tuple((i, 255 - i % 255) for i in range(256))


def rounding():
    """Exercise adjacent packed values across all possible half-step boundaries."""
    checked = 0
    for n in (*range(1, 33), 65, 255, 256, 257, 2047, 2048, 2049, (1 << 28) + 7):
        if n <= 32:
            samples = range(255 * n + 1)
        else:
            samples = [0, 255 * n]
            for level in range(255):
                mid = level * n + n // 2
                samples.extend((mid - 1, mid, mid + 1))
        for start in range(0, len(samples), 128):
            part = samples[start:start + 128]
            pack, render = _plan("image", (n,) * len(part))
            equal(render(pack(part)), bytes((2 * x + n) // (2 * n) for x in part))
            checked += len(part)
    return checked


def edge_math():
    # Just below, at and above the safe chunk length for every byte maximum.
    for value in range(1, 256):
        n = 65520 // value
        sizes = (0, n - 1, n, n + 1, 2 * n + 1)
        got = tuple(_totals(map(bytes, sizes), bytes([value]) * 256))
        equal(got, tuple(value * k for k in sizes))

    # Lengths here are virtual. Force prefix carries past the 16-, 32-
    # and 64-bit thresholds without allocating the corresponding blocks.
    for n in (0, 1, 255, 256, 1 << 25, 1 << 58):
        sizes = (n, 0, n + 1, n + 2, n, 8, 9)
        pack, render = _plan("archive", sizes)
        values = tuple(255 * k for k in sizes)
        expected = [0]
        for x in values:
            expected.append(expected[-1] + (x + 23) // 16 * 16)
        equal(render(pack(values)), tuple(expected))


def main(target):
    history = []
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            pair = verify(target, payload)
            history.append(pair)
            print(seed, name, "ordered answers", len(pair[0]))
    for p in extra():
        history.append(verify(target, p))
    edge_math()
    print("rounding values", rounding())
    for saved, expected in history:
        equal(saved, expected)
    print("passed", len(history), "jobs and", sum(len(pair[0]) for pair in history), "answers")


if __name__ == "__main__":
    if len(argv) != 2 or not __debug__:
        raise SystemExit(__doc__)
    main(load(argv[1]))
