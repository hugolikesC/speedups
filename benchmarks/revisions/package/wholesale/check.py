"""Run with python3 -B check.py PATH_TO_VALIDATE_PY using the trusted validator."""

import ast
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workload import cases, merge, reference, scan


def load_validator(path):
    spec = spec_from_file_location("snapshot_validator", path)
    tree = ast.parse(spec.loader.get_source(spec.name))
    if not any(isinstance(n, ast.FunctionDef) and n.name == "validate" for n in tree.body):
        raise ValueError("expected a validator with a top-level validate function")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate


def same(answer, expected):
    for item in (answer, expected):
        assert type(item) is tuple
        assert tuple(map(type, item)) == (int, int, int, int, bool, bool)
    assert answer == expected, (answer, expected)


def exercise(data):
    expected = reference(data)
    same(scan(data), expected)
    for i in range(len(data) + 1):
        left = scan(data[:i])
        same(merge(left, scan(data[i:])), expected)
        for j in range(i, len(data) + 1):
            middle, right = scan(data[i:j]), scan(data[j:])
            same(merge(merge(left, middle), right), expected)
            same(merge(left, merge(middle, right)), expected)


def main(path):
    validate = load_validator(path)
    previous = None
    for seed in (1, 2):
        job = cases(seed)
        replies = validate(job)
        assert type(job) is dict and tuple(job) == ("export-line-endings",)
        _, _, docs = job["export-line-endings"]
        assert 48 <= len(docs) <= 64 and len(replies) == len(docs)
        assert docs == cases(seed)["export-line-endings"][2] and docs != previous
        previous = docs
        sizes = list(map(len, docs))
        assert 1_000_000 <= sum(sizes) <= 2_500_000
        assert min(sizes) < max(sizes) <= 131072
        duplicates = sum(a == b for a, b in zip(docs, docs[1:]))
        assert duplicates == 6
        for data, reply in zip(docs, replies):
            expected = reference(data)
            same(reply, expected)
            same(scan(data), expected)
            # Check a deliberately split CRLF when one occurs.
            cut = data.find(b"\r\n") + 1
            if cut:
                same(merge(scan(data[:cut]), scan(data[cut:])), expected)
        print(seed, len(docs), "snapshots", sum(sizes), "bytes",
              max(sizes), "largest", duplicates, "identical saves")

    same(scan(b""), (0, 0, 0, 0, False, False))
    same(merge(scan(b"\r"), scan(b"\n")), (2, 0, 1, 0, False, False))
    same(merge(scan(b"\n"), scan(b"\r")), (2, 1, 0, 1, True, True))
    same(scan(b"\r\r\n\n"), (4, 1, 1, 1, False, False))
    for n in range(5):
        for values in product((0, 10, 13, 255), repeat=n):
            exercise(bytes(values))
    for data in (b"123\t4", b"\r\n" * 9, b"\xff\r\n\n\x80\x00\r", b"a\rb\nc\r\n"):
        exercise(data)
    print("validator, reference and split checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
