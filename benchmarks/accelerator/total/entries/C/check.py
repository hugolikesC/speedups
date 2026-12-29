"""Value, type and call-budget checks against independent nested maps."""

from candidate import run


def verify(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw = {}
    keys = {}

    def counted_prepare(x):
        raw[x] = raw.get(x, 0) + 1
        return prepare(x)

    def counted_finish(x):
        keys[x] = keys.get(x, 0) + 1
        return finish(x)

    actual = run(counted_prepare, counted_finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    for calls, source in ((raw, items), (keys, middle)):
        budget = {}
        for x in source:
            budget[x] = budget.get(x, 0) + 1
        assert calls.keys() == budget.keys()
        assert all(1 <= count <= budget[x] for x, count in calls.items())
    return sum(raw.values()), sum(keys.values())


def identity(x):
    return x


def flag(x):
    return (None, False, (), 0, b"", "", frozenset())[x % 7]


def main():
    assert run(len, str, (b"lime", b"plum", b"fig")) == ("4", "4", "3")
    verify((), len, str)
    verify((b"sample",), len, flag)
    for n in (2, 47, 48, 49, 257, 2048):
        assert verify(tuple(range(n)), lambda x: 2 * x, flag) == (n, n)
    values = tuple(range(4096))
    assert verify(values, lambda x: x % 7, flag) == (4096, 7)
    assert verify(values, lambda x: "flat", lambda x: None) == (4096, 1)
    assert verify(("red",) * 200, len, flag) == (1, 1)
    # A rare middle value forces a miss after projecting the sampled keys.
    middle = values[:2015] + (9000,) + values[2016:]
    assert verify(middle, lambda x: 20 if x == 9000 else x % 3, flag) == (4096, 4)
    raw = (b"a", b"aa") * 640 + (b"aaa",) + (b"a", b"aa") * 640
    assert verify(raw, len, flag) == (3, 3)
    # Exercise grouping at both stages, including a change of key type.
    records = tuple("slot-%03d" % (i % 70) for i in values)
    verify(records, lambda x: bytes([int(x[-3:]) % 2]), lambda x: (x, None))
    verify(tuple(i % 39 for i in values), lambda x: str(x % 7), str.upper)
    verify((-1, -2, 1 << 400, -(1 << 400)) * 1024, identity, lambda x: x + 2)
    # Distinct edges hide the repeated middle from both samples.
    hidden = verify(values, lambda x: x if x < 256 or x >= 3840 else -1, flag)
    assert hidden == (4096, 4096)
    # The opposite case suggests a small vocabulary but has a long unique middle.
    verify((0,) * 128 + values + (0,) * 128, identity, flag)
    verify((b"small", b"large", b"extra", b"x") * 32768, len, flag)
    print("OK  values, types, fresh and repeated keys, callback budgets and boundaries")


if __name__ == "__main__":
    main()
