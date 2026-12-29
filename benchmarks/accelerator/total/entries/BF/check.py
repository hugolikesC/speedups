"""Check ordered answers and per-argument callback budgets."""

from collections import Counter

from candidate import run


def checked(prepare, finish, items):
    mids = tuple(map(prepare, items))
    expected = tuple(map(finish, mids))
    first, second = Counter(), Counter()

    def project(x):
        first[x] += 1
        return prepare(x)

    def complete(x):
        second[x] += 1
        return finish(x)

    actual = run(project, complete, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    assert first <= Counter(items)
    assert second <= Counter(mids)
    return sum(first.values()), sum(second.values())


def grade(index):
    return (None, False, (), 0)[index % 4]


def main():
    assert run(len, grade, ()) == ()
    assert run(len, grade, (b"abc",)) == (0,)
    assert run(len, grade, ("", "a", "bc", "def", "abcd")) == (None, False, (), 0, None)
    assert checked(str, len, tuple(range(8192))) == (8192, 8192)
    assert checked(len, grade, (b"label",) * 512) == (1, 1)

    # All inputs distinct, many intermediate hits, including falsy answers.
    ids = tuple(range(4096))
    assert checked(lambda i: bytes((i % 4,)), lambda s: grade(s[0]), ids) == (4096, 4)
    assert checked(lambda i: str(i % 64), int, ids[::-1]) == (4096, 64)
    repeated = tuple(i % 256 for i in ids)
    assert checked(lambda i: i % 4, grade, repeated) == (256, 4)

    # An unsampled key invalidates optimistic coverage at either stage.
    assert checked(str, len, (6,) * 1007 + (7,) + (6,) * 16) == (2, 2)
    assert checked(lambda i: int(i == 1007), grade, ids[:1024]) == (1024, 2)
    late = tuple(2 if i == 4063 else i % 2 for i in ids)
    assert checked(lambda i: i, grade, late) == (3, 3)
    checked(lambda i: i % 2, grade, late)
    assert checked(late.__getitem__, grade, ids) == (4096, 3)
    checked(lambda s: s[-1:], bytes.upper, (b"east", b"west", b"south") * 71 + (b"port",))

    assert hash(-1) == hash(-2)
    checked(lambda i: i, grade, (-1, -2, -1, -1) * 40)
    checked(lambda i: -1 - (i % 2), grade, ids)
    for n in (0, 1, 15, 16, 17, 63, 64, 65, 257, 1001):
        items = tuple(str(i if i % 7 else i % 3) for i in range(n))
        checked(len, grade, items)
        checked(lambda s: s.encode("ascii"), bytes.upper, items[::-1])

    # Repeated headers and footers can exaggerate reuse in a unique body.
    assert checked(lambda i: i if 32 <= i < 4064 else -1, grade, ids) == (4096, 4033)
    pattern = tuple(range(509))
    limit = 131072
    largest = (pattern * (1 + limit // len(pattern)))[:limit]
    assert checked(lambda i: i % 4, grade, largest) == (509, 4)
    assert run(str, len, (17,) * 80) == (2,) * 80
    assert run(str, int, (17,) * 80) == (17,) * 80


if __name__ == "__main__":
    main()
