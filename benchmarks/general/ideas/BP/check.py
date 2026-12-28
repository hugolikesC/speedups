"""Independent byte indexing, boundary cases and accounting checks."""

from itertools import product

from experiment import Direct, Plan, audit, examples


def indexed(spec, data):
    path, outputs = spec
    for t in path:
        data = bytes(t[x] for x in data)
    return tuple(bytes(t[x] for x in data) for t in outputs)


def compare(spec, chunks):
    direct, plan = Direct(*spec), Plan(*spec)
    retained = []
    for chunk in chunks:
        expected = indexed(spec, chunk)
        actual = plan.apply(chunk)
        assert type(actual) is tuple and all(type(x) is bytes for x in actual)
        assert actual == direct.apply(chunk) == expected
        retained.append((actual, expected))
    del plan
    assert all(a == b for a, b in retained)


def main():
    codes = bytes(range(256))
    # All length-one and length-two paths and output tuples over the four
    # functions on {0, 1}, lifted to 256 values by fixing all other codes.
    maps = tuple(bytes(pair) + codes[2:] for pair in product(range(2), repeat=2))
    lists = [(t,) for t in maps] + list(product(maps, repeat=2))
    chunks = (b"", codes[:255], b"\0", b"\1", codes[:255], b"\0", codes, b"")
    for spec in product(lists, repeat=2):
        compare(spec, chunks)

    many = tuple(bytes((v * (2*i+1) + i) % 256 for v in codes) for i in range(64))
    compare((many, many[::-1]), (codes * 64, b"x", codes))
    specs = examples()
    plans = tuple(Plan(*spec) for spec in specs)
    for n in (0, 1, 255, 1, 257, 1024, 2):
        for spec, plan in zip(specs, plans):
            data = (codes * 4)[:n]
            assert plan.apply(data) == indexed(spec, data)

    for p, k in product(range(1, 5), repeat=2):
        spec = many[:p], many[-k:]
        for sizes in ([], [0], [256, 1], [256*k, 1], [1, 0, 17, 256, 1025],
                      [256]*k + [1], [1050], [32]*40):
            n = sum(sizes)
            base, payload, build, decisions = audit(spec, sizes)
            assert base == [(p+k)*sum(map(bool, sizes)), (p+k)*n]
            buys = (p-1)*(n > 256) + k*(n > 256*k)
            assert build == [buys, 256*buys]
            offline_extra = (p-1)*min(n, 256) + min(n, 256*k)
            actual_extra = payload[1] + build[1] - k*n
            assert offline_extra <= actual_extra <= 2*offline_extra
            assert decisions <= sum(map(bool, sizes))
    print("400 lifted specs, maximum shape, interleaving and 128 cost checks passed")


if __name__ == "__main__":
    main()
