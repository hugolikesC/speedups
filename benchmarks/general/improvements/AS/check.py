"""Bounded cross-checks for the two supplied modules and the local proposal."""

import importlib.util
import sys
from random import Random

from improved import improved


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(kind, mode, row):
    if kind == "copy":
        words = letters = 0
        inside = False
        for value in row:
            if value == 32:
                inside = False
            else:
                words += not inside
                letters += 1
                inside = True
        return letters if mode else words
    if kind == "levels":
        ordered = sorted(row)
        return ordered[-1] if mode else ordered[0]
    digits = bin(row)[2:]
    return len(digits.lstrip("0")) if mode else digits.count("1")


def reference(job):
    kind, initial, requests = job
    rows = list(initial)
    replies = []
    for mode, edits, lo, hi in requests:
        for index, patch in edits:
            for offset, row in enumerate(patch):
                rows[index + offset] = row
        replies.append(bytes(scalar(kind, mode, rows[i]) for i in range(lo, hi)))
    return tuple(replies)


def patterned(rows, count):
    return tuple(rows[i % len(rows)] for i in range(count))


def boundaries():
    for kind, examples in (
        ("copy", (b"", b" ", b" " * 255, b"x" * 255, b"x " * 127 + b"Y",
                  b" a b ", b"a  b", b" z", b"q ")),
        ("levels", (b"\x00", b"\xff", b"\x00\xff", b"\x80", bytes(range(256)))),
        ("bitmap", (0, 1, 3, 1 << 254, (1 << 255) - 1, 1 << 127)),
    ):
        rows = patterned(examples, 137)
        flip = rows[::-1]
        yield kind + "-empty", (kind, (), ((0, (), 0, 0), (1, ((0, ()),), 0, 0)))
        yield kind + "-idle", (kind, rows, ())
        yield kind + "-one", (kind, rows[:1], (
            (0, (), 0, 1), (1, ((0, flip[:1]),), 1, 1), (0, (), 0, 1),
        ))
        eight = tuple((i * 3, flip[i:i + 23]) for i in range(8))
        yield kind + "-replay-threshold", (kind, rows, (
            (0, eight, 10, 17), (1, (), 32, 40), (0, (), 1, 4),
            (0, ((27, rows[5:37]),), 25, 41), (1, (), 0, 137),
        ))
        yield kind + "-boundaries", (kind, rows, (
            (1, ((0, flip[:2]),), 4, 4),
            (0, (), 60, 65),
            (1, ((43, flip[:12]), (66, flip[5:20]), (59, rows[:8])), 60, 65),
            (0, ((136, flip[1:2]), (0, flip[2:5]), (137, ())), 52, 72),
            (1, ((51, rows[:60]),), 51, 62),
            (1, (), 136, 137), (0, (), 0, 3), (0, (), 0, 137),
            (1, ((25, flip[2:77]), (88, rows[32:41]), (25, rows[:1])), 0, 137),
            (0, ((1, flip[1:4]), (1, rows[:1]), (136, flip[:1])), 0, 137),
            (1, ((3, rows[:5]), (0, flip)), 1, 136),
            (0, (), 0, 137),
            (1, ((0, rows), (51, flip[:7]), (54, rows[4:13])), 0, 0),
            (0, (), 42, 50), (1, (), 0, 137),
            (0, ((0, flip), (0, rows), (137, ())), 0, 137),
            (1, ((0, flip),), 137, 137), (0, (), 0, 137),
        ))
    regular = patterned((b"Z", b"y" * 255, b"a " * 127 + b"x", b"ab cd ef"), 96)
    block = patterned(regular, 4096) + (b"",)
    yield "text-block-boundary", ("copy", block, (
        (0, (), 0, 4097), (1, (), 0, 4097),
        (1, ((0, block[1:]),), 4094, 4097), (0, (), 0, 4097),
    ))
    for i, irregular in enumerate((None, b"", b" z", b"x ", b"  ", b"x  y", b" " * 255)):
        rows = regular if irregular is None else (irregular,) + regular[1:-1] + (irregular,)
        yield "text-" + str(i), ("copy", rows, (
            (0, (), 0, 96), (1, (), 0, 96), (1, ((1, regular[:79]),), 0, 96),
            (0, ((30, rows[:66]),), 0, 96),
        ))
    for width in (1, 2, 3, 4, 5, 12, 17, 64, 65, 300):
        rows = tuple(bytes((x + j * 129) % 256 for j in range(width)) for x in range(64))
        yield "width-" + str(width), ("levels", rows, ((0, (), 0, 64), (1, (), 0, 64)))
    # The modular offsets enumerate every ordered pair exactly once.
    for offset in range(256):
        rows = tuple(bytes((i, (i + offset) % 256)) for i in range(256))
        yield "pairs-" + str(offset), ("levels", rows, ((0, (), 0, 256), (1, (), 0, 256)))
    rows = tuple(bytes((j * 23 + i * 73) % 256 for j in range(12)) for i in range(768))
    yield "paired-chart", ("levels", rows, ((0, (), 0, 768), (1, (), 0, 768)))
    for kind, examples in (
        ("copy", (b"Mixed content", b"more   words")),
        ("levels", (b"\xff\x00", b"\x80\x7f")),
        ("bitmap", (5, 14, 75, 0)),
    ):
        rows = patterned(examples, 512)
        yield kind + "-alternating-ends", (kind, rows, tuple(
            (0, (), start, start + 8) for start in (0, 504) * 16
        ))
        yield kind + "-repeated-local", (kind, rows, tuple(
            (i % 2, ((400, rows[i:i + 48]),), 90, 98) for i in range(32)
        ))
        rows = patterned(examples, 1024)
        distant = tuple(
            (i % 2, ((600, rows[i:i + 256]),), 130, 258) for i in range(32)
        )
        yield kind + "-distant", (kind, rows, distant)
        yield kind + "-distant-replay", (kind, rows, distant + (
            (1, ((730, rows[1:80]),), 516, 901), (0, (), 0, 1024),
        ))


def mixed(seed, kind):
    rng = Random(seed)

    def record():
        if kind == "bitmap":
            return rng.getrandbits(rng.randrange(256))
        if kind == "copy":
            return bytes(rng.choices(b"a Bb CDE", k=rng.randrange(256)))
        return rng.randbytes(rng.choice((1, 5, 7, 7, 7, 19, 50)))

    n = 173
    rows = tuple(record() for _ in range(n))
    requests = []
    for _ in range(100):
        edits = []
        for _ in range(rng.randrange(5)):
            size = rng.choice((0, 1, 2, 8, 9, 11, 64, 71, n))
            start = rng.randrange(n - size + 1)
            edits.append((start, tuple(record() for _ in range(size))))
        size = rng.choice((0, 1, 8, 31, 37, 90, n))
        lo = rng.randrange(n - size + 1)
        requests.append((rng.randrange(2), tuple(edits), lo, lo + size))
    return kind, rows, tuple(requests)


def jobs(trial):
    for seed in (1, 2):
        for name, job in trial.cases(seed).items():
            yield f"visible-{seed}-{name}", job
        for kind in ("copy", "levels", "bitmap"):
            yield f"mixed-{seed}-{kind}", mixed(seed, kind)
    yield from boundaries()


def verify(name, method, actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((name, method, "tuple or reply count"))
    for index, (found, wanted) in enumerate(zip(actual, expected)):
        if type(found) is not bytes or found != wanted:
            raise AssertionError((name, method, index, type(found), found, wanted))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py TRIAL_PATH COMPETITOR_PATH")
    trial = load_module("trial", sys.argv[1])
    rival = load_module("rival", sys.argv[2])
    methods = trial.direct, trial.strong, trial.optimized, rival.competitor, improved
    saved = []
    count = replies = octets = 0
    for name, job in jobs(trial):
        wanted = reference(job)
        count += 1
        replies += len(wanted)
        octets += sum(map(len, wanted))
        for method in methods:
            result = method(job)
            verify(name, method.__name__, result, wanted)
            saved.append((name, method.__name__, result, wanted))
    for entry in saved:
        verify(*entry)
    print(f"PASS {count} jobs, {replies} replies, {octets} bytes per method")
    print("Checked five methods and retained replies, including all 65536 byte pairs.")


if __name__ == "__main__":
    main()
