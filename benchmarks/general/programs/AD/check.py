"""Independent row-wise answers and interface checks for trial.py."""

from itertools import product
from random import Random

import trial


def reference(payload):
    op, data, lo, hi = payload
    if op == "cycles":
        reports = []
        for i, (load, energy) in enumerate(zip(data[::2], data[1::2])):
            if lo <= load <= hi:
                if reports and reports[-1][1] == i:
                    a, _, total = reports[-1]
                    reports[-1] = (a, i + 1, total + energy)
                else:
                    reports.append((i, i + 1, energy))
        return tuple(reports)
    size = 4 if op == "clear" else 8
    output = bytearray()
    for p in range(0, len(data), size):
        row = data[p:p + size]
        if op == "clear":
            output.extend(bytes(4) if lo <= row[-1] <= hi else row)
        elif lo <= row[4] <= hi:
            output.extend(row)
    return bytes(output)


def allowed(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            allowed(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bool, bytes)


def verify(payload):
    expected = reference(payload)
    answers = []
    for method in (trial.optimized, trial.direct, trial.strong):
        got = method(payload)
        assert got == expected and type(got) is type(expected)
        answers.append(got)
    return answers, expected


def edge_jobs(values, lo, hi):
    ramp = bytes(i % 256 for i in range(len(values)))
    for op, size, offset in (("clear", 4, 3), ("orders", 8, 4), ("cycles", 2, 0)):
        packed = bytearray(b"\xff" * (len(values) * size))
        packed[size - 2 if offset else 1::size] = ramp
        packed[offset::size] = values
        verify((op, bytes(packed), lo, hi))


def main():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in names)
    saved = []
    previous = {}
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        for name, payload in jobs.items():
            assert previous.get(name) != payload
            allowed(payload)
            assert len(repr(payload)) < 1 << 20
            results, expected = verify(payload)
            for result in results:
                allowed(result)
                assert len(repr(result)) < 1 << 20
            saved.append((results, expected))
        assert jobs == trial.cases(seed)
        previous = jobs

        rng = Random(seed)
        for n in (1, 31, 32, 33, 63, 64, 65, 513):
            samples = rng.randbytes(n)
            for lo, hi in ((0, 0), (0, 255), (255, 255), (60, 214)):
                edge_jobs(samples, lo, hi)
            edge_jobs(b"\x80" + bytes(n - 1), 128, 128)
            edge_jobs(b"\xff" + bytes(n - 1) + b"\xff", 255, 255)

    for n in range(8):
        for bits in product((0, 1), repeat=n):
            mask = bytes(bits)
            spans = list(trial._runs(mask))
            rebuilt = [i for a, b in spans for i in range(a, b)]
            assert rebuilt == [i for i, on in enumerate(bits) if on]
            assert all(b < c for (_, b), (c, _) in zip(spans, spans[1:]))
            edge_jobs(mask, 1, 1)
            edge_jobs(b"".join(bytes([x]) * 32 for x in bits), 1, 1)

    assert all(reply == want for replies, want in saved for reply in replies)
    print("Packed record checks passed")


if __name__ == "__main__":
    main()
