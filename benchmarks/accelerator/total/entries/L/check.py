"""Small differential checks for first-use mapping."""

from collections import Counter

from candidate import run


def tracked(fn, inputs):
    calls = Counter()

    class Callback:
        def __getattribute__(self, name):
            raise AssertionError("inspected callback")

        def __call__(self, key):
            assert inputs and type(key) is type(inputs[0])
            calls[key] += 1
            return fn(key)

    return Callback(), calls


def compare(got, expected):
    assert type(got) is type(expected)
    if type(got) is tuple:
        assert len(got) == len(expected)
        for left, right in zip(got, expected):
            compare(left, right)
    else:
        assert got == expected


def check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    first, raw_calls = tracked(prepare, items)
    last, key_calls = tracked(finish, prepared)
    compare(run(first, last, items), expected)
    assert raw_calls <= Counter(items)
    assert key_calls <= Counter(prepared)
    return sum(raw_calls.values()), sum(key_calls.values())


def main():
    labels = (None, False, (), 0, "", b"", (True, 1, (False, 0)))
    assert check((), str, len) == (0, 0)
    assert check((b"7",), int, lambda x: ()) == (1, 1)
    assert check(("café",) * 131072, str.encode, len) == (1, 1)
    assert check(tuple(range(1000)), str, str.encode) == (1000, 1000)
    assert check(tuple(range(1000)), lambda x: b"x", lambda k: False) == (1000, 1)

    unique = tuple(range(4096))
    assert check(unique, lambda x: str(x % 7), lambda k: labels[int(k)]) == (4096, 7)
    repeated = tuple(bytes([i % 128]) for i in unique)
    assert check(repeated, lambda b: b[0] % 7, labels.__getitem__) == (128, 7)

    # Checking adjacent positions filters a single recurring field.
    def periodic(i):
        return 0 if i % 64 == 8 else i + 1

    assert check(unique, periodic, int) == (4096, 4096)

    # Two recurring fields can fool both probes. The cache is per call.
    def paired(i):
        column = i % 64
        return -column if column in (8, 9) else i + 1

    assert check(unique, paired, int) == (4096, 3970)
    assert check(unique, paired, str) == (4096, 3970)
    # A repeating cycle can also look distinct in the strided sample.
    assert check(unique, lambda i: i % 191, str) == (4096, 4096)

    formats = (int, str, lambda i: str(i).encode())
    for raw in formats:
        for cooked in formats:
            for size in (2, 63, 64, 65, 97, 511):
                rows = tuple(raw(i if i % 4 else -1 - i % 3) for i in range(size))
                check(rows, lambda x: cooked(int(x) % 11),
                      lambda k: labels[int(k) % 7])
    print("Mapping checks passed")


if __name__ == "__main__":
    main()
