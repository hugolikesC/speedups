"""Bounded full-result comparisons. Supply reviewed trial and competitor files."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(actual) is tuple:
        return len(actual) == len(expected) and all(
            exact(a, b) for a, b in zip(actual, expected))
    return actual == expected


def snapshot(value):
    if type(value) is tuple:
        return tuple(snapshot(x) for x in value)
    if type(value) is bytes:
        return bytes(bytearray(value))
    return value


def edges():
    for tag in ("queue", "wrap", "pack"):
        yield "empty", (tag, ())
        yield "duplicates", (tag, (b"",) * 3)
        yield "short and mixed", (tag, tuple(bytes(xs) for n in range(5)
                                             for xs in product((0, 1, 72, 255), repeat=n)))
    for tag, pattern, values in (
        ("queue", b"\xf0\x00\xff\x12\x0e\xef\x64\x31", (0, 1, 15, 240, 255)),
        ("wrap", b"\0\0\xff\xfeGHI\x01\x01\x46\x00\x03", (0, 1, 2, 71, 72, 73, 254, 255)),
        ("pack", b"\x00\xff\x00\x03\x03\x01\x01\x01", (0, 1, 2, 3, 255)),
    ):
        base = pattern * 8
        changes = [base[:i] + bytes((v,)) + base[i+1:]
                   for i in range(len(base)) for v in values]
        yield "single substitutions", (tag, (base, *changes, base))
        # Require a new working reference after unrelated streams.
        other = bytes(255 - x for x in base)
        yield "reference replacement", (tag, (base, changes[1], other, other[:-1] + b"z",
                                                base, other, other[1:], other[1:-1] + b"a"))
    for n in (63, 64, 91, 92, 1448, 1449):
        # Include an initial gap, signed increments and positive excursions
        # that recover after a negative unreflected balance.
        yield "queue lane widths", ("queue", (b"\xff" * n, b"\xf0" * n,
               (b"\x01\xf0\x04\x0e" * n)[:n], (b"\x0f\xf1\x33" * n)[:n], b"\x0f" * n))
    yield "lane width cap", ("queue", (b"\x0f" * 23200,))
    yield "propagation without shared state", ("queue", tuple(
        bytes((first,)) + b"\x0f" * 4096 for first in (15, 0, 1, 2, 3)))
    for n in (254, 255, 256, 509, 510, 511):
        base = b"x" * n + b"y" + b"x" * n
        versions = [base, b"x" * len(base)]
        for i in (0, 1, n - 1, n, n + 1, len(base) - 1):
            for insert in (b"y", b"xx", b"yxy", b"xyz"):
                versions.append(base[:i] + insert + base[i + len(insert):])
        yield "run split and merge", ("pack", tuple(versions))
    for tag, body in (("queue", b"\x00" + b"\x10" * 4096),
                      ("wrap", b"\x01" * 4097),
                      ("pack", b"\xff" * 4097)):
        changes = (bytes((x,)) + body[1:] for x in (2, 9, 15, 0, 71))
        yield "long propagation", (tag, (body, *changes))
    # A sequence with enough free capacity to absorb a negative difference
    # only near the end. The positive difference reaches the following idle.
    base = b"\x0f" + b"\x10" * 300 + b"\xf0" + b"\x10" * 257 + b"\xf0" * 61
    yield "slack threshold", ("queue", (base, b"\x00" + base[1:],
                                        base[:1] + b"\x0f" + base[2:],
                                        base[:1] + b"\x03" + base[2:]))
    for tag in ("wrap", "pack", "queue"):
        data = (bytes(range(256)) * 33)
        yield "wide sparse", (tag, (data, data[:117] + b"\xff" * 50 + data[167:],
                                     data[:-1] + b"q", data[1:] + data[:1]))
    # Reflow lasts almost to the end for some versions. The final two
    # streams fall on either side of the changed-byte admission threshold.
    base = b"\x01" * 1600
    yield "adverse reflow", ("wrap", (base, *(base[:i] + b"\x03" + base[i+1:]
                                               for i in range(10)),
                                      b"\x02" + b"\x01" * 1599,
                                      (b"\x03" + b"\x01" * 15) * 100,
                                      (b"\x03" + b"\x01" * 15) * 99 + b"\x03\x03" + b"\x01" * 14))


def random_edges(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for tag, choices in (
            ("queue", b"\x00\x0f\x01\xf0\x10\x11\x12\x80\x20\x32\x43"),
            ("wrap", b"\x00\x01\x02\x05\x09\x20\x46\x47\x48\x49\x80\xfe\xff"),
            ("pack", b"\x00\x01\x02\xff")):
        for case in range(20):
            n = 32 + pick(520)
            if case % 4 == 0:
                base = choices[1:2] * n
            elif case % 4 == 1:
                base = bytes(pick(13) + 1 for _ in range(n))
            else:
                base = bytes(choices[pick(len(choices))] for _ in range(n))
            batch = [base]
            for j in range(12):
                child = bytearray(base)
                start = pick(n)
                for k in range(1 + pick(n // 16 + 1)):
                    i = (start + k) % n if j % 2 else pick(n)
                    child[i] = choices[pick(len(choices))] if case % 2 else pick(256)
                batch.append(bytes(child))
            yield f"edits {seed} {case}", (tag, tuple(batch))
    # Similar net service and gap allow a difference to persist through
    # many groups and then contract in several steps.
    for case in range(8):
        base = bytes((0x0f, 0x0f)) + bytes((0x31, 0x32, 0x32, 0x33)[pick(4)]
                                          for _ in range(1025))
        versions = [base]
        for _ in range(8):
            child = bytearray(base)
            for _ in range(4):
                child[pick(len(base))] = pick(256)
            versions.append(bytes(child))
        yield f"slow drain {seed} {case}", ("queue", tuple(versions))


def describe(trial, payload):
    """Model transition and event counts only where admission rules agree."""
    tag, streams = payload
    base, *others = dict.fromkeys(streams)
    n = len(base)
    step, initial, _ = trial._operations(tag)

    def trace(data):
        state = initial
        out = []
        for x in data:
            before = state
            state, part = step(state, bytes((x,)))
            out.append((before, part))
        return out

    match = 32 <= n <= 8192
    for data in others:
        diff = [x ^ y for x, y in zip(base, data) if x != y]
        match &= (len(data) == n and len(diff) <= n // 16
                  and sum(d.bit_count() for d in diff) <= min(n // 3, 128))
    if not match:
        print("  outside shared sparse admission", len(others) + 1, "distinct")
        return
    old = trace(base)
    edits = replay = events = 0
    for data in others:
        active = False
        for i, (state, part) in enumerate(trace(data)):
            different = base[i] != data[i]
            # The exact-state rival replays precisely on a changed byte or
            # a different incoming state. Compare only the repaired portions.
            replay += different or state != old[i][0]
            if different:
                edits += 1
                active = True
            elif tag == "wrap" and active and (part or data[i] > 72):
                events += 1
                if old[i][1]:
                    active = False
            elif tag == "pack" and active:
                events += 1
                active = False
    # For queues use the conservative bound before any successful group skips.
    bound = replay if tag == "queue" else edits + events
    print("  distinct", len(others) + 1, "reference bytes", n, "edits", edits,
          "replayed bytes", replay, "repair event bound", bound)


def main(trial, rival):
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    batches = streams = 0

    def compare(name, payload, retain=False):
        nonlocal batches, streams
        original = snapshot(payload)
        expected = trial.direct(payload)
        for method in methods:
            result = method(payload)
            if not exact(result, expected):
                row = next((i for i, (a, b) in enumerate(zip(result, expected))
                            if not exact(a, b)), None)
                raise AssertionError((name, payload[0], method.__name__, row))
            assert exact(payload, original)
            if retain:
                saved.append((result, snapshot(expected)))
        batches += 1
        streams += len(payload[1])

    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            compare((seed, name), payload, True)
            print("passed", seed, name, payload[0], len(payload[1]))
            describe(trial, payload)
    for name, payload in edges():
        compare(name, payload)
    for seed in (1, 2):
        for name, payload in random_edges(seed):
            compare(name, payload)
    assert all(exact(actual, expected) for actual, expected in saved)
    print("passed", batches, "batches,", streams, "streams,", len(saved), "retained replies")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply trial.py and competitor.py")
    main(load("original", sys.argv[1]), load("rival", sys.argv[2]))
