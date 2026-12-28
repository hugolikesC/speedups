"""Run python3 -B check.py /path/to/trial.py on the reviewed source."""

import importlib.util
import sys

from competitor import competitor


def reference(job):
    op, data, lo, hi = job
    width, at = {"clear": (4, 3), "orders": (8, 4), "cycles": (2, 0)}[op]
    out = bytearray()
    spans = []
    start, total = None, 0
    for i in range(len(data)//width):
        row = data[i*width:(i+1)*width]
        hit = lo <= row[at] <= hi
        if op == "clear":
            out.extend(bytes(4) if hit else row)
        elif op == "orders":
            if hit:
                out.extend(row)
        elif hit:
            if start is None:
                start = i
            total += row[1]
        elif start is not None:
            spans.append((start, i, total))
            start, total = None, 0
    if start is not None:
        spans.append((start, len(data)//2, total))
    return tuple(spans) if op == "cycles" else bytes(out)


def exact(answer, expected):
    assert type(answer) is type(expected)
    if type(expected) is tuple:
        assert len(answer) == len(expected)
        for a, b in zip(answer, expected):
            exact(a, b)
    else:
        assert answer == expected


def extras():
    ramp = bytes(range(256))
    samples = (b"", b"\x00", b"\xff", b"\xff\x00\xff", b"\x00\xff\x00",
               ramp + ramp[::-1], b"\x00\xff" * 256, b"\xff" * 513,
               b"\x00\xff" * 32 + bytes(448), b"\x00\xff" * 33 + bytes(446),
               bytes(700) + b"\x00\xff" * 128)
    for op, w, k in (("clear", 4, 3), ("orders", 8, 4), ("cycles", 2, 0)):
        for values in samples:
            n = w * len(values)
            data = bytearray((ramp * (n//256 + 1))[:n])
            data[k::w] = values
            for lo, hi in ((0, 0), (255, 255), (0, 255), (13, 192)):
                yield op, bytes(data), lo, hi
    # Fragmented pixels cross a block boundary and end in a cleared pixel.
    yield "clear", b"\x00\x80\xff\xff\x7f\xff\xaa\x00"*8193, 0, 127
    yield "cycles", b"\x03\xff"*513, 3, 3


def main(filename):
    spec = importlib.util.spec_from_file_location("reviewed_trial", filename)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (competitor, trial.direct, trial.strong, trial.optimized)
    saved = []
    for seed in (1, 2):
        group = trial.cases(seed)
        assert tuple(group) == ("first", "second", "third", "adverse")
        for payload in group.values():
            expected = reference(payload)
            for method in methods:
                answer = method(payload)
                exact(answer, expected)
                saved.append((answer, expected))
    for job in extras():
        expected = reference(job)
        for method in methods:
            exact(method(job), expected)
    for answer, expected in reversed(saved):
        exact(answer, expected)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
