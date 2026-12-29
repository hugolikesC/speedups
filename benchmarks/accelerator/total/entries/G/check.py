"""Compare full, ordered results and debit each callback from its input budget."""

from collections import Counter

from candidate import run


def same(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert a == b


def check(items, prepare, finish, calls=None):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_left, mid_left = Counter(items), Counter(middle)

    def first(x):
        assert raw_left[x] > 0
        raw_left[x] -= 1
        return prepare(x)

    def second(x):
        assert mid_left[x] > 0
        mid_left[x] -= 1
        return finish(x)

    same(run(first, second, items), expected)
    if calls is not None:
        n = len(items)
        assert (n - sum(raw_left.values()), n - sum(mid_left.values())) == calls


def echo(x):
    return x


def as_bytes(i):
    return str(i).encode("ascii")


class Answer:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("the answer was tested for truth")


def main():
    answers = (False, 0, None, (), b"", ("ok", (False,)))
    check((), echo, str, (0, 0))
    check(("41",), int, str, (1, 1))
    for n in (2, 15, 16, 17, 63, 64, 65, 4097):
        check(tuple(range(n)), str, int, (n, n))
    check((b"x",) * 100, len, answers.__getitem__, (1, 1))
    check(tuple(range(2000)), lambda x: b"one", lambda x: None, (2000, 1))

    for encode in (int, str, as_bytes):
        raw = tuple(encode(i % 37) for i in range(4096))
        for convert in (int, str, as_bytes):
            check(raw, lambda x: convert(int(x) % 6),
                  lambda x: answers[int(x)], (37, 6))

    mixed = tuple(i if i % 7 else -1 for i in range(900)) + (-1, -2, 7) * 600
    check(mixed, lambda x: x % 6, answers.__getitem__)
    check(mixed[::-1], str, as_bytes)
    token = Answer()
    opaque = run(echo, lambda x: token, mixed)
    assert type(opaque) is tuple and len(opaque) == len(mixed)
    assert all(x is token for x in opaque)

    # Compress runs at both stages and restore a recurring sequence of runs.
    grouped = tuple(i // 64 for i in range(16384))
    check(grouped, lambda x: x // 64 % 2, answers.__getitem__, (256, 2))
    boundary = (b"a",) * 32768 + (b"bb",) * 32768 + (b"a",) * 32768 + (b"ccc",) * 32768
    check(boundary, len, answers.__getitem__, (3, 3))

    # Adjacent probes agree but most runs are short. Abandon run collection.
    misleading = tuple(i - (i % 17 == 1) for i in range(256))
    check(misleading, echo, str, (256, 256))

    # A shifted middle span meets a filled grid cell.
    prefix = tuple(range(1024))
    shifted = prefix + prefix[128:] + tuple(range(1024, 1152))
    check(shifted, echo, str, (1152, 1152))

    # Complementary cells catch a repeated span missed in the first stage.
    offset = tuple(range(1408)) + tuple(range(128, 768))
    check(offset, echo, str, (2048, 1408))

    # The same sequence is visible to the raw sample but missed in stage two.
    copies = tuple(range(1408)) + tuple(range(640))
    check(copies, echo, str, (1408, 1408))
    check(tuple(range(2048)), lambda x: x % 1408, str, (2048, 2048))
    print("Passed value, type, callback budget and boundary checks.")


if __name__ == "__main__":
    main()
