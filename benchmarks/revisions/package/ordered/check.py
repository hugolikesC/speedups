"""Validate complete ledgers and both parenthesizations of small split cases."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product

from workload import cases, merge, reference, scan


def _require(condition):
    if not condition:
        raise AssertionError("ledger check failed")


def _same(actual, expected):
    _require(type(actual) is type(expected))
    if type(expected) is tuple:
        _require(len(actual) == len(expected))
        for a, b in zip(actual, expected):
            _same(a, b)
    else:
        _require(actual == expected)


def _examples():
    yield b""
    yield b"\t"
    yield b"D\n\tD"
    yield b"\xff\tD\r\n\x00\tW\n\tM"
    yield b"\tD\n\tD\n\tW\n\tD\n\tD\n"
    yield b"x\tD\nignored\ny\tD\n"
    for n in (1, 2, 3):
        for tokens in product((b"\tD\n", b"\tW\n", b"\tM\n"), repeat=n):
            yield b"".join(tokens)


def _splits(data):
    expected = reference(data)
    _same(scan(data), expected)
    for i in range(len(data) + 1):
        a = scan(data[:i])
        _same(merge(a, scan(data[i:])), expected)
        for j in range(i, len(data) + 1):
            b = scan(data[i:j])
            c = scan(data[j:])
            _same(merge(merge(a, b), c), expected)
            _same(merge(a, merge(b, c)), expected)


def check(path):
    spec = spec_from_file_location("snapshot_validator", path)
    validator = module_from_spec(spec)
    spec.loader.exec_module(validator)
    saved = []
    prior = None
    for seed in (1, 2):
        sample = cases(seed)
        answers = validator.validate(sample)
        (name, (_, _, docs)), = sample.items()
        _require(48 <= len(docs) <= 64 and len(answers) == len(docs))
        total = sum(map(len, docs))
        _require(1000000 <= total <= 2500000 and max(map(len, docs)) <= 131072)
        _require(docs[27][:9] != docs[28][:9])
        _require(docs == cases(seed)[name][2])
        if prior is not None:
            _require(prior[0] == name and prior[1] != docs)
        prior = name, docs
        for data, answer in zip(docs, answers):
            expected = reference(data)
            _same(answer, expected)
            _same(scan(data), expected)
            saved.append((answer, expected))
        print(seed, len(docs), "snapshots,", total, "bytes, largest", max(map(len, docs)))
    for data in _examples():
        _splits(data)
    _same(scan(b"\tD\n\tD\n\tM\n\tD\n\tD\n")[2], (5, 0, 1, 2, 2, 2, 2, 0))
    for answer, expected in saved:
        _same(answer, expected)
    print("ok", len(saved), "complete replies plus split checks")


if __name__ == "__main__":
    check(sys.argv[1])
