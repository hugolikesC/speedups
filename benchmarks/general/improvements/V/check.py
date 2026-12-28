"""Differential checks. Pass the reviewed trial and competitor source files."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python source file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_reply(name, method, answer, snapshots, expected):
    if type(answer) is not tuple or len(answer) != len(snapshots):
        raise AssertionError((name, method, "wrong outer type or length"))
    for row, (value, data) in enumerate(zip(answer, snapshots)):
        if type(value) is not bytes or len(value) != len(data):
            raise AssertionError((name, method, row, "wrong state string type or length"))
        if expected is not None and value != expected[row]:
            i = next(i for i, x in enumerate(value) if x != expected[row][i])
            raise AssertionError((name, method, row, i, value[i], expected[row][i]))


def synthetic():
    for tag, alphabet in (("stock", (0, 128, 132)),
                          ("columns", (8, 9, 65)),
                          ("light", (0, 88, 168))):
        yield "empty job", (tag, ())
        yield "zeros and repeats", (tag, (b"", b"\0", b"\0\0", b"\0", b"\xff\0",
                                          b"\xff\0", b"\xff", b"", bytes(range(256))))
        words = tuple(bytes(w) for n in range(5) for w in product(alphabet, repeat=n))
        yield "mixed lengths", (tag, tuple(y for pair in zip(words, reversed(words))
                                           for y in pair))
        # A new job per pair ensures that a memo hit cannot hide the splice.
        short = [w for w in words if len(w) <= 2]
        for a, b in product(short, repeat=2):
            if len(a) != len(b):
                yield f"splice {a!r} to {b!r}", (tag, (a, b))
        # Many changes across a full stream, with no long equal islands.
        yield "dense churn", (tag, tuple(bytes(alphabet[(i + j + i // (j + 1)) % 3]
                                              for i in range(251)) for j in range(1, 9)))
        # Every later distinguished event is forced back to the same state.
        reset = bytes((0 if tag != "columns" else 10,))
        old = bytes((alphabet[1],)) + reset + bytes((alphabet[1],)) * 251 + reset
        new = bytes((alphabet[2],)) + old[1:-1] + bytes((alphabet[2],))
        yield "isolated edits", (tag, (old, new, old, new, old))
        # Keep the same joins with distinct 32-byte blocks in the middle.
        old = old[:2] + bytes(range(251)) + reset
        new = new[:2] + old[2:-1] + new[-1:]
        yield "distinct middle", (tag, (old, new))
        # Zero-valued canonical suffixes, overlap and empty changed intervals.
        tail = bytes((alphabet[1],)) * 319
        events = bytes(alphabet)
        yield "shifts", (tag, (events + tail, events[:2] + tail, tail, events + tail[1:],
                               events[1:] + tail, events[:1] + tail, b"", tail[:-2]))
        # Exercise changed spans and unchanged gaps on both sides of thresholds.
        for length in (7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 129, 257):
            segment = bytes((alphabet[1],)) * length
            blocks = (segment + bytes((alphabet[0],))) * 3
            changed = (segment + bytes((alphabet[2],))) * 3
            yield f"gap {length}", (tag, (blocks, changed, changed[1:], blocks[:-1]))

    # Visit every reachable incoming state with each distinct event class.
    stock = b"".join(bytes((0, 128 + s, event))
                     for s in range(25) for event in range(256))
    columns = b"".join(b"\r" + b"\t" * (s // 8) + b"x" * (s % 8) + bytes((event,))
                       for s in range(128) for event in (8, 9, 10, 13, 65))
    light = b"".join(bytes((s, event)) for s in (0, 255) for event in range(256))
    for tag, data in (("stock", stock), ("columns", columns), ("light", light)):
        yield "transition coverage", (tag, (data, data[::-1]))

    # Constant differences in both directions, then partial clipping, a
    # boundary in the old history, a second island and eventual convergence.
    hold = b"\x80" * 120
    tail = hold + b"\x8a" + hold + b"\x69" + hold + b"\xff" + hold
    yield "partial saturation", ("stock", tuple(bytes((x,)) + tail
                                                 for x in (128, 132, 126, 133, 124)))
    yield "stock sweep", ("stock", tuple(bytes((x,)) + hold * 4 for x in range(116, 141)))
    for d in range(1, 24):
        for base, delta in ((117, d), (139, -d)):
            yield f"stock offset {delta}", ("stock", (bytes((base,)) + hold,
                                                       bytes((base + delta,)) + hold))
    for a, b in ((0, 255), (255, 0)):
        yield f"opposite bounds from {a}", ("stock", (bytes((a,)) + hold,
                                                      bytes((b,)) + hold))
    trail = b"x" * 90 + b"\t" + b"y" * 127 + b"\b" + b"z" * 91 + b"\r" + b"v" * 44
    yield "tab rotations", ("columns", tuple(bytes((x,)) + trail for x in (10, 9, 65, 8)))
    yield "semantic repeats", ("columns", (b"abc\r", b"xyz\n", b"\0\xff!\r"))
    yield "neutral drift", ("light", tuple(bytes((x,)) + b"\x58" * 300 + b"\xa8"
                                           for x in (87, 168, 167, 255)))
    yield "forced modes", ("light", (b"\0\x58\xa8", b"\x57\xa7\xff", b"\1\1\xff"))
    # Neither history meets, and nearly every guard probe finds an obstacle.
    yield "adverse backspaces", ("columns", tuple(b"x" * k + b"\b" * (40 - k)
                                                   + b"x\b" * 256 for k in range(23, 32)))
    yield "adverse boundaries", ("stock", tuple(bytes((x,)) + hold * 6
                                                for x in (116, 140, 117, 139, 118)))


def main(paths):
    if len(paths) != 2:
        raise SystemExit("usage: check.py TRIAL.py COMPETITOR.py")
    trial = load("original", paths[0])
    rival = load("rival", paths[1])
    methods = trial.strong, trial.optimized, rival.competitor, improved
    jobs = [(f"seed {seed} {key}", value) for seed in (1, 2)
            for key, value in trial.cases(seed).items()]
    jobs.extend(synthetic())
    saved = []
    for name, payload in jobs:
        tag, snapshots = payload
        label = name, tag
        expected = trial.direct(payload)
        check_reply(label, "direct", expected, snapshots, None)
        for method in methods:
            reply = method(payload)
            check_reply(label, method.__name__, reply, snapshots, expected)
            saved.append((label, method.__name__, reply, snapshots, expected))
    for args in saved:
        check_reply(*args)
    print(f"Passed {len(jobs)} jobs, {sum(len(p[1]) for _, p in jobs)} snapshots, "
          f"{len(saved)} complete replies rechecked.")


if __name__ == "__main__":
    main(sys.argv[1:])
