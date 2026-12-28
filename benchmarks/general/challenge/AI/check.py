"""Run python3 -B check.py PATH_TO_TRIAL_PY to check the reviewed submission."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import groupby
from random import Random
import sys

from competitor import competitor


def reference(tag, data):
    # Include the state at every boundary for a separate work comparison.
    if tag == "queue":
        arrival = finish = waits = 0
        states = [0]
        for job in data:
            arrival += job // 16
            start = max(arrival, finish)
            waits += start - arrival
            finish = start + 1 + job % 16
            states.append(finish - arrival)
        return (waits, finish - arrival), states
    if tag == "wrap":
        lines = [0]
        states = [0]
        for word in data:
            if word == 0:
                lines.append(0)
            elif not lines[-1]:
                lines[-1] = word
            elif word + 1 <= 72 - lines[-1]:
                lines[-1] += word + 1
            else:
                lines.append(word)
            states.append(lines[-1])
        return (len(lines) - 1, lines[-1]), states
    states = [(0, 0)]
    codes = []
    for color, run in groupby(data):
        count = len(list(run))
        while count:
            part = min(count, 255)
            codes.extend((part, color))
            states.extend((color, k) for k in range(1, part + 1))
            count -= part
    return bytes(codes), states


def exact(value, expected):
    assert type(value) is type(expected)
    if type(expected) is tuple:
        assert len(value) == len(expected)
        for a, b in zip(value, expected):
            exact(a, b)
    else:
        assert value == expected


def verify(target, payload, compare_work=False):
    tag, streams = payload
    records = {s: reference(tag, s) for s in dict.fromkeys(streams)}
    expected = tuple(records[s][0] for s in streams)
    actual = competitor(payload)
    for result in (actual, target.direct(payload), target.strong(payload), target.optimized(payload)):
        exact(result, expected)
    if compare_work:
        base = streams[0]
        states = records[base][1]
        width = target._BLOCK
        blocks = set()
        repaired = len(base)
        for s, (_, before) in records.items():
            blocks.update((before[i], s[i:i+width]) for i in range(0, len(s), width))
            if s != base:
                n = len(s)
                assert 32 <= n == len(base) <= 8192
                assert sum((x ^ y).bit_count() for x, y in zip(s, base)) <= min(128, n // 3)
                repaired += sum(x != y or before[i] != states[i]
                                for i, (x, y) in enumerate(zip(s, base)))
        print(tag, "reference + repair steps", repaired, "distinct block bytes",
              sum(len(block) for _, block in blocks))
    return actual, expected


def challenges():
    yield ()
    yield (b"", b"", b"")
    yield (b"", b"\xff", b"\x00", b"\xff", b"", bytes(range(256)))
    yield (bytes(range(256)),) * 7
    yield (b"\x00\x47\x01\x48\x49\x00" * 20, b"\x01\x46\x01\x00" * 30)
    yield (b"\xfe" * 64, b"\x0e\xfe" * 32, b"\xff" * 64, b"\xe0" * 64)
    yield (b"\xff" * 8193, b"\x00" * 8193)
    for n in (31, 32, 63, 64, 254, 255, 256, 510, 511, 1024):
        base = b"\x05" * n
        streams = [base]
        for i in (0, 1, n//2, n-2, n-1, 253, 254, 255, 256):
            if i < n:
                streams.append(base[:i] + b"\x04" + base[i+1:])
        streams.extend((base[:-1], streams[1], base, b""))
        yield tuple(streams)
    for seed in (1, 2):
        draw = Random(seed).random
        for n in (65, 513):
            base = bytes(int(256 * draw()) for _ in range(n))
            streams = [base]
            for count in (1, 2, 3, 8, 16, 50, n):
                changed = bytearray(base)
                for _ in range(count):
                    changed[int(n * draw())] = int(256 * draw())
                streams.append(bytes(changed))
            yield tuple(streams + streams[::-1])


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            saved.append(verify(target, payload, name != "adverse"))
    count = 0
    for streams in challenges():
        for tag in ("pack", "queue", "wrap"):
            verify(target, (tag, streams))
            count += 1
    for answer, wanted in saved:
        exact(answer, wanted)
    print("Passed eight generated jobs and", count, "extra batches")


if __name__ == "__main__":
    main(sys.argv[1])
