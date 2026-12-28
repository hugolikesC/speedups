"""Run with python3 -B check.py path/to/validate.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from workload import cases, merge, reference, scan


def exact(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for a, b in zip(got, want):
            exact(a, b)
    else:
        assert got == want


def pieces(data, cuts, want):
    result = scan(b"")
    at = 0
    for end in cuts:
        result = merge(result, scan(data[at:end]))
        at = end
    exact(merge(result, scan(data[at:])), want)


def edges():
    exact(scan(b""), (0, None, None, (0,) * 8, (0,) * 8))
    exact(scan(bytes((3, 1, 0, 1))), (4, 3, 1, (3, 1) + (0,) * 6, (2, 1) + (0,) * 6))
    for seq in product((0, 1, 3, 128, 255), repeat=3):
        data = bytes(seq)
        whole = reference(data)
        exact(scan(data), whole)
        for a in range(4):
            for b in range(a, 4):
                x, y, z = scan(data[:a]), scan(data[a:b]), scan(data[b:])
                exact(merge(merge(x, y), z), whole)
                exact(merge(x, merge(y, z)), whole)
    for data in (bytes(range(256)) * 2, b"\xff" * 513, b"\x00" * 511,
                 b"\xaa\x55" * 260 + b"\x81"):
        want = reference(data)
        exact(scan(data), want)
        for cut in range(len(data) + 1):
            exact(merge(scan(data[:cut]), scan(data[cut:])), want)


def check_seed(validator, seed):
    sample = cases(seed)
    replies = validator.validate(sample)
    _, _, docs = sample["loom-lift-audit"]
    assert docs == cases(seed)["loom-lift-audit"][2]
    total = sum(map(len, docs))
    assert len(replies) == len(docs) == 56
    assert 1_000_000 <= total <= 2_500_000 and max(map(len, docs)) <= 131072
    resized = 0
    for i, (doc, reply) in enumerate(zip(docs, replies)):
        n = len(doc)
        assert n % 1024 == 0
        markers = (n // 4, n // 2, 3 * n // 4)
        for pos in markers:
            assert doc[pos:pos + 256] == b"\x55\xaa" * 128
        want = reference(doc)
        exact(reply, want)
        exact(scan(doc), want)
        cuts = [p + delta for p in markers for delta in (-1, 0, 1, 127, 255, 256, 257)]
        pieces(doc, cuts, want)
        if i:
            old = docs[i - 1]
            same = [j for j, (a, b) in enumerate(zip(old, doc)) if a == b]
            if n == len(old):
                assert same == [j for p in markers for j in range(p, p + 256)]
            else:
                resized += 1
                assert not same
    assert resized == 1
    print(seed, len(docs), len(docs[0]), len(docs[-1]), total)
    return docs[0]


def main(path):
    spec = spec_from_file_location("validator", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    edges()
    first = check_seed(module, 1)
    second = check_seed(module, 2)
    assert first != second
    print("All checks passed.")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit(__doc__)
    main(argv[1])
