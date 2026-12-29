"""Deterministic comparisons with a direct two-stage map."""

from collections import Counter

from candidate import run


def check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    raw_calls, final_calls = [], []

    def first(x):
        raw_calls.append(x)
        return prepare(x)

    def second(x):
        final_calls.append(x)
        return finish(x)

    result = run(first, second, items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(result, expected))
    assert Counter(raw_calls) <= Counter(items)
    assert Counter(final_calls) <= Counter(prepared)
    return len(raw_calls), len(final_calls)


def main():
    assert run(int, str, ()) == ()
    assert run(int, str, (b"13",)) == ("13",)
    labels = ("ink:11", "paper:9", "ink:14")
    assert run(lambda row: row.split(":")[0], str.upper, labels) == ("INK", "PAPER", "INK")

    for n in (0, 1, 2, 31, 32, 33, 127, 128, 129, 511, 4097):
        check(tuple(range(n)), str, str.encode)
        check(tuple(str(i % 11) for i in range(n)), int, lambda x: x * x)

    answers = {-1: None, -2: False, 0: (), 1: 0}
    check((-1, -2, -1, 1, 0) * 101, int, answers.__getitem__)
    check(tuple(range(1027)), lambda x: x % 4 - 2, answers.__getitem__)
    panels = tuple(b"%02d-%d" % (i % 5, i % 41) for i in range(4091))
    first, second = check(panels, lambda x: x[:2], int)
    assert second < first < len(panels)
    block = tuple(range(57))
    assert check(block * 16, str, len)[0] == len(block)

    cold = tuple(range(-2048, 0))
    hot = (37,) * 384
    for batch in (cold + hot, hot + cold):
        assert check(batch, str, len)[0] < len(batch)
    assert check(cold + cold[::-1], int, str)[0] == len(cold)

    ids = tuple(range(2432))
    assert check(ids, lambda i: i if i < 2048 else -1, str)[1] < len(ids)
    assert check(ids, lambda i: b"", lambda x: None) == (len(ids), 1)

    # Short repeated edges can fool both samples. The exact cardinality
    # check then declines the table, after the cost of building it.
    edges = (1,) * 32 + cold + (2,) * 32
    assert check(edges, int, int) == (len(edges), len(edges))

    largest = (b"constant",) * 131072
    assert check(largest, bytes.upper, lambda x: ()) == (1, 1)
    print("ok")


if __name__ == "__main__":
    main()
