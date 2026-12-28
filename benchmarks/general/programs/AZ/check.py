"""Independent value checks for the three batch implementations."""

from itertools import product

from trial import cases, direct, label, optimized, strong


def oracle(payload):
    if len(payload) == 3:
        data, arg, spans = payload
        op = "expand"
    else:
        op, data, arg, spans = payload
    result = []
    for a, b in spans:
        if op in ("rgb", "expand"):
            result.append(b"".join(arg[data[i]] for i in range(a, b)))
        elif op == "sales":
            lines = (f"{n},{q},{q * price}\n" for n, q, price, void in data[a:b]
                     if not void)
            result.append("".join(lines).encode("ascii"))
        elif op == "rises":
            positions = []
            for i in range(a, b):
                if i and data[i] >= arg and data[i - 1] < arg:
                    positions.append(i)
            result.append(tuple(positions))
        else:
            assert op == "upper"
            result.append(bytes(x - 32 if 97 <= x <= 122 else x for x in data[a:b]))
    return tuple(result)


def allowed(obj, depth=0):
    if type(obj) is tuple:
        return depth < 12 and all(allowed(x, depth + 1) for x in obj)
    if type(obj) is int:
        return obj.bit_length() <= 256
    if type(obj) is str:
        return obj.isascii()
    return obj is None or type(obj) in (bool, bytes)


def verify(payload):
    expected = oracle(payload)
    for fn in (direct, strong, optimized):
        result = fn(payload)
        assert type(result) is tuple and result == expected, fn.__name__
        assert allowed(result)
    return expected


def small_checks():
    palette = tuple(bytes((i, 255 - i, 0)) for i in range(256))
    table = (b"", b"x", b"abc", b"\xff\x00") * 64
    sales = ((10, 2, 50, False), (11, 1, 7, True),
             (12, 3, 200, False), (13, 4, 25, True))
    jobs = (("rgb", bytes(range(4)), palette), ("sales", sales, None),
            ("rises", bytes((2, 5, 4, 6)), 5), ("upper", b"z.Z1", None),
            (bytes(range(4)), table))
    spans = [(a, b) for a in range(5) for b in range(a, 5)]
    for job in jobs:
        verify(job + ((),))
        verify(job + (((1, 2),),))
        for x, y in product(spans, repeat=2):
            verify(job + ((x, y, x),))
        verify(job + (((3, 4), (0, 1), (2, 4), (0, 3), (1, 1), (0, 4)),))
    for job in (("rgb", b"", palette), ("sales", (), None), ("rises", b"", 3),
                ("upper", b"", None), (b"", table)):
        verify(job + (((0, 0), (0, 0)),))
    assert optimized(("rises", bytes((2, 5, 4, 6)), 5,
                      ((1, 4), (3, 4), (1, 2), (4, 4)))) == ((1, 3), (3,), (1,), ())


def main():
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    small_checks()
    saved = []
    first = cases(1)
    print("seed job requests distinct direct_positions strong_positions union_positions")
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == cases(seed)
        for key, payload in jobs.items():
            assert allowed(payload) and len(repr(payload)) < 2**20
            if seed == 2:
                assert payload[1] != first[key][1] and payload[-1] != first[key][-1]
            expected = verify(payload)
            assert len(repr(expected)) < 2**20
            saved.append((optimized(payload), expected))
            spans = payload[-1]
            unique = set(spans)
            positions = {i for a, b in unique for i in range(a, b)}
            extent = max(positions) - min(positions) + 1
            volume = sum(b - a for a, b in unique)
            print(seed, key, len(spans), len(unique), sum(b - a for a, b in spans),
                  min(volume, extent), len(positions))
        assert jobs == cases(seed)
    assert all(result == expected for result, expected in saved)
    print("All complete ordered results matched.")


if __name__ == "__main__":
    main()
