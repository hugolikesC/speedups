"""Check exact results and compare callback arguments against direct budgets."""

from collections import Counter

from candidate import run


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __getattribute__(self, name):
        raise AssertionError("unexpected attribute access")

    def __eq__(self, other):
        raise AssertionError("unexpected output comparison")

    def __bool__(self):
        raise AssertionError("unexpected truth test")


marker = Opaque()
outputs = (None, False, (), 0, b"", "", marker)


class Group(Opaque):
    def __call__(self, number):
        return str(number // 4).encode()


class Label(Opaque):
    def __call__(self, group):
        return outputs[int(group) % len(outputs)]


def audit(items, prepare, finish):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    raw_left, mid_left = Counter(items), Counter(keys)
    calls = [0, 0]

    def p(x):
        assert type(x) is type(items[0]) and raw_left[x] > 0
        raw_left[x] -= 1
        calls[0] += 1
        return prepare(x)

    def f(y):
        assert type(y) is type(keys[0]) and mid_left[y] > 0
        mid_left[y] -= 1
        calls[1] += 1
        return finish(y)

    for fn, end in ((p, f), (prepare, finish)):
        got = run(fn, end, items)
        assert type(got) is tuple and len(got) == len(expected)
        for actual, want in zip(got, expected):
            assert type(actual) is type(want)
            assert actual is want or actual == want
    return tuple(calls)


def main():
    assert audit((), str, len) == (0, 0)
    assert audit((b"one",), len, str) == (1, 1)
    for n in (2, 15, 16, 17, 257, 2049):
        assert audit(tuple(range(n)), str, str.encode) == (n, n)
    assert audit((b"x",) * 131072, len, lambda k: False) == (1, 1)

    # Both stages repeat in cycles, with a partial final cycle.
    cycle = tuple(i % 46 for i in range(1133))
    assert audit(cycle, lambda i: str(i % 23), str.encode) == (46, 23)
    # One late exception to a cycle and one to a constant run.
    near = cycle[:-2] + (99, cycle[-1])
    assert audit(near, int, str) == (47, 47)
    assert audit((0,) * 100 + (7,) + (0,) * 155, str, len) == (2, 2)
    assert audit((0,) + (1,) * 100, str, len) == (2, 2)
    for n in (16, 31, 32, 64, 129):
        for width in range(1, n):
            stream = tuple(i % width for i in range(n))
            audit(stream, lambda i: str(i // 3), str.encode)

    encode = lambda i: str(i).encode()
    for raw in (int, str, encode):
        items = tuple(raw(i // 3) for i in range(576))
        for middle in (int, str, encode):
            assert audit(items, lambda x: middle(int(x) // 4), Label()) == (192, 48)
    assert audit(tuple(range(512)), Group(), Label()) == (512, 128)
    mixed = tuple(0 if i % 5 else i for i in range(503))
    audit(mixed, Group(), Label())
    assert hash(-1) == hash(-2)
    # A period can itself include duplicate keys. A run at the start
    # instead takes the memo path, where equal hashes must stay separate.
    inputs = tuple(range(512))
    assert audit(inputs, lambda x: -1 if x % 5 else -2, str) == (512, 5)
    assert audit(inputs, lambda x: -1 if x % 5 < 3 else -2, str) == (512, 2)

    # Two saved cheap calls can induce a table holding almost every key.
    sparse = tuple(range(4096))
    assert audit(sparse, lambda i: 0 if i < 3 else i, int) == (4096, 4094)


if __name__ == "__main__":
    main()
