"""Run with python3 -B check.py path/to/trial.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from competitor import competitor


def oracle(payload):
    tag, records, batches = payload
    if tag == "kits":
        convert = sum
    elif tag == "notices":
        convert = " ".join
    else:
        def convert(rgb):
            return "".join(format(c, "02x") for c in rgb)
    return tuple(tuple(convert(records[i]) for i in row) for row in batches)


def verify(target, payload):
    expected = oracle(payload)
    value_type = int if payload[0] == "kits" else str
    for run in (target.direct, target.strong, target.optimized, competitor):
        output = run(payload)
        assert type(output) is tuple and output == expected
        for row in output:
            assert type(row) is tuple and all(type(value) is value_type for value in row)
    return output, expected


def counts(job):
    # Row sizes entering each verification scan and reusable output slots.
    old = new = reuse = 0
    widths = {}
    for row in job[2]:
        n = len(row)
        if not n:
            continue
        i = row[0]
        if i == row[-1] == row[n // 2]:
            old += n
        if n > 1 and i == row[1] == row[n // 2]:
            new += n
        if all(j == i for j in row):
            if widths.get(i) == n:
                reuse += n
            widths[i] = n
    return sum(map(len, job[2])), old, new, reuse


def main(path):
    spec = spec_from_file_location("trial_under_test", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            saved.append(verify(target, payload))
            print(seed, name, *counts(payload))

    complete = tuple(row for n in range(7) for row in product(range(3), repeat=n))
    for tag, records in (
        ("kits", ((17, 5), (8,), (20, 2))),
        ("rgb", (b"\x00\x80\xff", b"ABC", b"XYZ")),
        ("notices", (("A", "B"), ("C",), ("D", "E"))),
    ):
        for rows in (complete, complete[::-1], ((), (), ()), (), ((2,),)):
            saved.append(verify(target, (tag, records, rows)))
        saved.append(verify(target, (tag, (), ((),))))
        for at in range(33):
            row = (1,) * at + (2,) + (1,) * (32 - at)
            saved.append(verify(target, (tag, records, ((1,) * 33, row, (1,) * 33))))
        large = records * 400
        index = int("998")
        rows = ((index,) * 64, (0, 1199, index), tuple(int("998") for _ in range(64)),
                (index,) * 7, (index,), (), (index,) * 64)
        saved.append(verify(target, (tag, large, rows)))
        saved.append(verify(target, (tag, large[::-1], rows)))
    assert all(reply == expected for reply, expected in saved)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
