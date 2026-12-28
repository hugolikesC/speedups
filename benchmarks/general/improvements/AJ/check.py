"""Full-output checks against a scalar interpreter and four comparison methods."""

import importlib.util
import sys
from itertools import product
from math import gcd

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(payload):
    tag, state, data = payload
    total = 0
    output = bytearray()
    for x in data:
        if tag == "frames":
            if x > 255 - state:
                total += 255 - state
                output.append(state)
                state = 0
            state += x
        elif tag == "export":
            if x == 34:
                state = 1 - state
            if x == 44 and state == 0:
                total += 1
                x = 9
            output.append(x)
        elif tag == "screen":
            carry, state = divmod(state + x, 255)
            total += carry
            output.append(carry * 255)
        else:
            raise ValueError(tag)
    return state, total, bytes(output)


def edges():
    for tag, upper in (("frames", 255), ("screen", 254), ("export", 1)):
        for state in (0, upper):
            for raw in (b"", b"\x00", b"\xff", b"\x00\xff\xff\x00",
                        b'"\t,,","a",\x00', bytes(range(256)), b"\x00" * 400,
                        b"\xff" * 401, b",," * 101, b'"' * 63, b'"' * 64):
                yield tag, state, raw

    # Repeated prefixes, trailing zeros, exact fills and partial last cycles.
    for values in product((0, 1, 127, 128, 255), repeat=3):
        word = bytes(values)
        for state in (0, 93, 255):
            yield "frames", state, word * 71 + b"\x00\x01"
    for size in (1, 2, 13, 127, 128, 254, 255):
        for n in (254, 255, 256, 511, 1021):
            yield "frames", 1, bytes([size]) * n

    for state in (0, 1):
        for word in (b'","', b'"\t,,', b',"\x00"\t"', b'",\t\xff', b'"""',
                     b',,,', b"no commas", b'\t,,\t""\t,'):
            for n in (55, 56):
                yield "export", state, word * n + b',\t"'

    # Vary the column stride, the number of complete or truncated cycles,
    # and the starting residual independently.
    for shift in (0, 1, 3, 5, 15, 17, 51, 85, 127, 173, 254):
        word = bytes((0, 255, shift, 1, 254))
        for copies in (13, 27, 84, 255, 256, 519):
            for state in (0, 254):
                yield "screen", state, word * copies
    for length in (15, 16, 63, 64, 254, 255, 256, 8191, 8192, 8193):
        block = b"\xfe" * length + b"\x01" * 20 + b"\x00" * 17 + b"\xff" * 29
        yield "screen", 254, block + bytes(range(40))


def hard_cases():
    # Identical material reappears after interruptions, invalidating last-hit
    # prefix proposals. A second family hides a longer period behind a short run.
    a = b'hub,"L,R",\t\x00\xff'
    b = bytes(range(37))
    c = b"\x21" * 31 + bytes(range(32))
    interrupted = (a * 51 + b"\x09" + b * 29 + b"\x0b") * 7 + a * 90
    noisy = bytes((i * i // 17 + i * 31) % 256 for i in range(319))
    for tag, state in (("frames", 197), ("screen", 131), ("export", 1)):
        yield tag, state, interrupted
        yield tag, state, c * 79 + c[:-1]
        yield tag, state, noisy + a * 337 + noisy + b * 61 + noisy
        yield tag, state, (noisy + bytes(range(256)) * 3) * 4
    yield "screen", 123, (b"\x07" * 16 + b"\x09" * 5) * 420
    yield "frames", 255, (b"\x00" * 228 + b"\x01\x02") * 30


def verify(payload, methods):
    expected = scalar(payload)
    for method in methods:
        result = method(payload)
        if (type(result) is not tuple or len(result) != 3
                or tuple(map(type, result)) != (int, int, bytes)
                or result != expected):
            raise AssertionError((method.__name__, payload[:2], len(payload[2]),
                                  payload[2][:40], expected[:2], repr(result)[:120]))
    return len(payload[2]), len(expected[2])


def compare_work(methods):
    # Compare recurrence lengths with a separate scalar traversal of each word.
    word = b"\x02" + b"\x01" * 30
    frames = ("frames", 32, word * 494)
    verify(frames, methods)
    state = frames[1]
    seen = set()
    while state not in seen:
        seen.add(state)
        state = scalar(("frames", state, word))[0]
    # Calculate successive cut phases from explicit cumulative byte totals.
    phases = set()
    absolute = 0
    used = frames[1]
    for size in frames[2]:
        if used + size > 255:
            phase = (absolute + 255 - used) % sum(word)
            if phase in phases:
                break
            phases.add(phase)
            used = 0
        absolute += size
        used += size
    assert (len(seen), len(phases)) == (247, 31)
    print("frames full bytes", len(frames[2]), "word recurrence bytes",
          len(seen) * len(word), "prefix entries", len(word) + 1,
          "distinct cut phases", len(phases))

    tile = bytes(range(64)) + b"\x01"
    job = ("screen", 244, tile * 96)
    verify(job, methods)
    period = 255 // gcd(sum(tile), 255)
    assert period == 255
    print("screen full bytes", len(job[2]), "period", period,
          "copies", 96, "columns", len(tile))

    # A wide tile is visible from the start. A unique header hides its period
    # from the shorter local probes while preserving alignment for chunk reuse.
    wide = bytes(x for i in range(768) for x in (i % 256, 85 * (i // 256)))
    stream = wide * 8
    assert sum(wide) % 255 == 0
    assert all(stream.find(stream[i:i + 24], i + 1, i + 1048) < 0
               for i in range(len(wide)))
    chunks = {wide[j:j + 128] for j in range(0, len(wide), 128)}
    assert len(chunks) == 12
    verify(("screen", 17, stream), methods)
    header = bytes(range(128))
    assert header not in chunks and stream.find(header[:24]) == -1
    stream = header + stream
    verify(("screen", 17, stream), methods)
    print("missed period after header", len(wide), "scalar bytes", len(stream),
          "distinct cached chunks", len(chunks) + 1, "cached scalar bytes",
          128 * (len(chunks) + 1))


def main(original, challenge):
    trial = load("trial", original)
    rival = load("challenge", challenge)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    for seed in (1, 2):
        for label, payload in trial.cases(seed).items():
            sizes = verify(payload, methods)
            print("seed", seed, label, "input and output bytes", *sizes)
    for label, jobs in (("edges", edges()), ("adversarial", hard_cases())):
        results = [verify(job, methods) for job in jobs]
        print(label, "jobs", len(results), "input bytes", sum(n for n, _ in results),
              "output bytes", sum(n for _, n in results))
    compare_work(methods)
    print("All five methods matched the scalar interpreter.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Pass the original module and the competing module in that order.")
    main(*sys.argv[1:])
