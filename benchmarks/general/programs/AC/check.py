"""Independent scalar references and order, boundary and immutability checks."""

from itertools import accumulate, product

from trial import cases, direct, label, optimized, strong


def shape(x, depth=0):
    if type(x) is tuple:
        assert depth < 12
        for item in x:
            shape(item, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert type(x) in (bytes, bool, type(None))


def scalar(kind, part, font):
    if kind == "stock":
        return -min(accumulate((x - 128 for x in part), initial=0))
    if kind == "width":
        return sum(font[a][b] for a, b in zip(b"\0" + part, part))
    # Reverse suffix maxima, independent of the forward scan and its joins.
    peak = best = 0
    for x in reversed(part):
        peak = max(x, peak)
        best = max(best, peak - x)
    return best


def check(payload):
    shape(payload)
    before = repr(payload)
    assert len(before) < 1048576
    kind, buf, config, queries = payload
    expected = tuple((t, scalar(kind, buf[a:b], config)) for t, a, b in queries)
    assert len(repr(expected)) < 1048576
    answers = []
    for solve in (direct, strong, optimized):
        reply = solve(payload)
        shape(reply)
        assert reply == expected
        assert all(type(v) is int and type(t) is int for t, v in reply)
        assert repr(payload) == before
        answers.append(reply)
    return answers, expected


def small():
    font = (bytes([0, 5, 4]), bytes([0, 2, 7]), bytes([0, 8, 3]))
    for kind in ("stock", "width", "rise"):
        alphabet = (1, 2) if kind == "width" else (0, 128, 255)
        config = font if kind == "width" else None
        check((kind, b"", config, ()))
        for n in range(6):
            queries = tuple((i - j, i, j) for i in range(n + 1)
                            for j in range(n, i - 1, -1))
            for values in product(alphabet, repeat=n):
                check((kind, bytes(values), config, queries))


def boundaries(payload):
    kind, data, config, _ = payload
    # Long batches, many duplicate endpoints and tokens, a disjoint break,
    # zero lengths, exact tile boundaries and a group containing one byte.
    queries = [(i % 5, i % 130, 320 - i % 65) for i in range(151)]
    queries.extend([(5, 347, 347), (1, 384, 512), (1, 511, 512),
                    (1, 511, 590), (-2**255, 0, 64), (8, 0, 128)])
    queries.extend((a, a, a + d) for d in (1, 63, 64, 65, 127, 128, 129, 256)
                   for a in (0, 1, 63, 64, 65))
    check((kind, data[:600], config, tuple(queries)))


def main():
    names = label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    small()
    saved = []
    last = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == cases(seed)
        for key, payload in jobs.items():
            saved.append(check(payload))
            boundaries(payload)
            if last is not None:
                assert payload[1] != last[key][1] and payload[3] != last[key][3]
        last = jobs
    assert all(all(answer == expected for answer in answers) for answers, expected in saved)
    print("ok")


if __name__ == "__main__":
    main()
