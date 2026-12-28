"""Check an inspected trial.py and the standalone challenger against scalar rules."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from random import Random

from competitor import competitor


def oracle(job):
    kind, rows, records, batches = job
    current = list(records)

    def render():
        if kind == "light":
            return tuple(bytes(sum(weight * source[c]
                                   for weight, source in zip(row, current)) // 256
                               for row in rows) for c in range(3))
        if kind == "kit":
            grams = []
            for gross, tare, units in current:
                q, rem = divmod(gross - tare, units)
                grams.append(q + int(rem != 0))
            return tuple(sum(q * g for q, g in zip(row, grams)) for row in rows)
        if kind == "log":
            return bytes(sum(1 for key in row if current[key][0] >= 3
                             and not current[key][1]) >= 8 for row in rows)
        raise ValueError(kind)

    snapshots = [render()]
    for batch in batches:
        for k, record in batch:
            current[k] = record
        snapshots.append(render())
    return tuple(snapshots)


def identical(actual, expected, where):
    if type(actual) is not type(expected):
        raise AssertionError((where, type(actual), type(expected)))
    if isinstance(expected, tuple):
        if len(actual) != len(expected):
            raise AssertionError((where, len(actual), len(expected)))
        for i, (a, b) in enumerate(zip(actual, expected)):
            identical(a, b, (where, i))
    elif actual != expected:
        raise AssertionError((where, actual, expected))


def edges():
    on, off, muted = (3, False), (2, False), (7, True)
    for kind, sample in (("light", b"\x00\xff\x00"),
                         ("kit", (17, 10, 2)), ("log", on)):
        yield kind, (), (), ()
        yield kind, (b"", b""), (), ((), ())
        yield kind, (), (sample,), ((), ((0, sample),))

    # Opposite deltas in RGB, low-byte carry, one channel at 255 after scaling.
    white, black = b"\xff" * 3, b"\x00" * 3
    rows = (bytes([255, 1]), bytes([1, 255]), bytes([128, 128]),
            bytes([0, 0]), bytes([1, 0]))
    yield ("light", rows, (white, white),
           (((0, black), (0, b"\x00\xff\x00")), ((1, b"\xff\x00\xff"),),
            ((0, white), (1, white)), (), ((1, black), (1, white))))
    yield ("light", (b"\x01" * 256,), (white,) * 256,
           (((255, black), (0, black)), ((0, white), (255, white))))

    full, zero = (65552, 17, 1), (4, 4, 5)
    yield ("kit", (b"\xff" * 256, bytes(range(256)), bytes(256)),
           (full,) * 256, (tuple((i, zero) for i in range(256)),
                           ((255, full), (255, zero)), ((0, (11, 10, 19)),)))
    yield ("kit", (bytes([3, 3]), bytes([0, 0])), (zero, full),
           (((0, full), (1, zero)), ((0, zero), (1, full)), (),
            ((0, (4, 3, 3)), (0, (15, 12, 3))), ((1, zero),)))

    for k, longest in ((1, 7), (1, 8), (8, 255), (9, 255), (31, 255),
                       (8, 256), (256, 257), (256, 255)):
        key = k - 1
        event = bytes([key])
        windows = (b"", event, event * 7, event * min(8, longest),
                   event * longest, bytes(range(min(k, longest))))
        yield ("log", windows, (on,) * k,
               (((key, off),), (), ((key, muted), (key, on)), ((key, muted),),
                ((key, off),), ((key, on), (key, off), (key, on))))
    # Each key occurs at least eight times. Capping per category works in one
    # byte through 31 keys. At 32, the sum would wrap to zero.
    for k in (8, 31, 32):
        dense = bytes(range(k)) * 40
        yield ("log", (dense, b"\x00" * 255, dense[::-1]), (on,) * k,
               (tuple((i, off) for i in range(1, k)), ((0, off),),
                ((k - 1, on),), tuple((i, on) for i in range(k))))
    # Visit every enabled subset once. Each transition toggles a single bit.
    windows = (b"\x00" * 600 + b"\x01" * 7 + b"\x02",
               b"\x07" * 300 + bytes(range(1, 7)) + b"\x02\x03",
               bytes(range(8)), b"\x06" * 7, b"")
    edits = []
    for i in range(1, 256):
        key = (i & -i).bit_length() - 1
        mask = i ^ (i >> 1)
        edits.append(((key, on if mask & (1 << key) else off),))
    yield "log", windows, (off,) * 8, tuple(edits)
    # Above 255 events, the low count byte alone would lose a threshold hit.
    yield ("log", (b"\x00" * 256, b"\x00" * 7 + b"\x01" * 249, b""),
           (on, muted), (((0, off), (1, on)), ((0, on),), ((1, off),)))


def mixed(seed):
    rng = Random(seed)
    for k, n in ((1, 4), (6, 12), (10, 10), (20, 2), (32, 33)):
        for kind in ("light", "kit", "log"):
            def source():
                if kind == "light":
                    return rng.randbytes(3)
                if kind == "kit":
                    tare = rng.randrange(512)
                    return (tare + rng.randrange(65536), tare, rng.randrange(1, 300))
                return rng.randrange(6), rng.choice((True, False))

            def row():
                if kind == "light":
                    shares = bytearray(k)
                    for _ in range(rng.randrange(256)):
                        shares[rng.randrange(k)] += 1
                    return bytes(shares)
                if kind == "kit":
                    return rng.randbytes(k)
                return bytes(rng.randrange(k) for _ in range(rng.randrange(90)))

            rows = tuple(row() for _ in range(n))
            records = tuple(source() for _ in range(k))
            edits = tuple(tuple((rng.randrange(k), source()) for _ in range(w))
                          for w in (1, 0, 2, k + 1, 1, k, 2))
            yield kind, rows, records, edits


def check(path):
    spec = spec_from_file_location("mixture_reference", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    controls = module.direct, module.strong, module.optimized
    saved = []
    supplied = frames = 0

    def verify(label, job):
        expected = oracle(job)
        for method in controls:
            identical(method(job), expected, (label, method.__name__))
        answer = competitor(job)
        identical(answer, expected, (label, "competitor"))
        saved.append((label, job, expected, answer))
        # A shorter stream must give exactly the same prefix of replies.
        middle = len(job[3]) // 2
        prefix = job[:3] + (job[3][:middle],)
        identical(competitor(prefix), expected[:middle + 1], (label, "prefix"))
        return len(expected)

    for seed in (1, 2):
        cases = module.cases(seed)
        identical(tuple(cases), ("first", "second", "third", "adverse"), "shapes")
        for label, job in cases.items():
            supplied += verify((seed, label), job)
        for i, job in enumerate(mixed(seed)):
            frames += verify((seed, "mixed", i), job)
    for i, job in enumerate(edges()):
        frames += verify(("edge", i), job)

    for label, job, expected, original in reversed(saved):
        identical(competitor(job), expected, (label, "repeat"))
        identical(original, expected, (label, "saved"))
    print(f"OK  {len(saved)} jobs  {supplied} supplied replies  "
          f"{frames} additional replies  4 methods  exact types, prefixes and replay")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    check(sys.argv[1])
