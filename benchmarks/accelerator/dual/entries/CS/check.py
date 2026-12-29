"""Value, dispatch and failure-order checks for the two-stage map."""

from sys import hash_info

import candidate


def _identity(value):
    return value


def _same(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for actual, want in zip(result, expected):
        assert type(actual) is type(want)
        assert actual == want


def _plain():
    def page(index):
        return index // 4 + 1

    def caption(number):
        return f"Page {number}"

    _same(candidate.run(page, caption, ()), ())
    _same(candidate.run(page, caption, (4,)), ("Page 2",))
    _same(candidate.run(page, caption, (0, 3, 4, 5, 11, 12)),
          ("Page 1", "Page 1", "Page 2", "Page 2", "Page 3", "Page 4"))
    _same(candidate.run(page, caption, (8,) * 200), ("Page 3",) * 200)

    events = []

    def prepare(x):
        events.append(("prepare", x))
        return x + 1

    def finish(x):
        events.append(("finish", x))
        return -x

    unique = tuple(range(9000))
    _same(candidate.run(prepare, finish, unique), tuple(-x - 1 for x in unique))
    assert events == [pair for x in unique for pair in (("prepare", x), ("finish", x + 1))]

    # Exercise both bounded tables beyond their capacity.
    churn = (-1, -1) + unique + (-1, 0, 1)
    revisits = []

    def encode(number):
        if number == -1:
            revisits.append("input")
        return str(number)

    def decode(text):
        if text == "-1":
            revisits.append("prepared")
        return int(text)

    _same(candidate.run(encode, decode, churn), churn)
    assert revisits == ["input", "prepared", "input", "prepared"]
    _same(candidate.run(_identity, lambda x: x + 7, churn), tuple(x + 7 for x in churn))


def _reuse():
    for inputs in ((-7, 2, 19), ("blue", "red", "gold"), (b"a", b"b", b"c")):
        seen = []

        def first(x):
            seen.append(x)
            return x

        _same(candidate.run(first, _identity, inputs * 400), inputs * 400)
        assert seen == list(inputs)

    # These integer keys have colliding hashes but different answers.
    p = hash_info.modulus
    collision = (0, p, -p, p * 2, 2**187) * 300
    _same(candidate.run(_identity, _identity, collision), collision)
    _same(candidate.run(lambda x: collision[x % 5], _identity, tuple(range(1500))), collision)

    # Distinguish same-spelling text and bytes under strict BytesWarning.
    keys = ("7", b"7", 7)
    answers = (None, False, 0)
    for _ in range(2):
        seen = []

        def convert(key):
            seen.append(key)
            return None if type(key) is str else False if type(key) is bytes else 0

        items = tuple(range(2100))
        _same(candidate.run(lambda i: keys[i % 3], convert, items), answers * 700)
        _same(tuple(seen), keys)

    # A cold window can be followed by a repeated intermediate.
    inputs = tuple(range(2048))
    seen = []

    def finish(x):
        seen.append(x)
        return x

    _same(candidate.run(lambda i: i if i < 1024 else -7, finish, inputs),
          inputs[:1024] + (-7,) * 1024)
    assert seen == list(range(1024)) + [-7]


def _deny(*args):
    raise AssertionError("unapproved operation on an opaque value")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _deny


class _Number(int, metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __int__ = _deny


class _Text(str, metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __str__ = _deny


class _Binary(bytes, metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __bytes__ = _deny


class _Opaque(metaclass=_Meta):
    __hash__ = None
    __getattribute__ = __bool__ = __eq__ = __ne__ = __str__ = __repr__ = _deny


class _NoAttributes:
    __getattribute__ = _deny

    def __call__(self, value):
        return value


def _mixed():
    hidden = (_Number(1), _Text("7"), _Binary(b"7"), _Opaque(), (_Opaque(),))
    values = (True, 1, 1.0, False, 0, "7", b"7", None) + hidden
    for items in (values * 90, (1,) * 1024 + values, hidden * 30):
        seen = []

        def finish(x):
            k = type(x)
            if k is not int and k is not str and k is not bytes:
                seen.append(k)
            return x

        result = candidate.run(_NoAttributes(), finish, items)
        assert type(result) is tuple and len(result) == len(items)
        assert all(type(x) is type(y) for x, y in zip(items, result))
        expected = [type(x) for x in items
                    if type(x) is not int and type(x) is not str and type(x) is not bytes]
        assert len(seen) == len(expected) and all(a is b for a, b in zip(seen, expected))

    repeated = (0, 2, 4) * 90
    _same(candidate.run(_NoAttributes(), _NoAttributes(), repeated), repeated)


def _failures(items, previous):
    for stage in ("p", "f"):
        for failure in (KeyError("field"), StopIteration("stop"), ValueError("range")):
            log = []

            def prepare(x):
                log.append(("p", x))
                if x == -1 and stage == "p":
                    raise failure
                return x

            def finish(x):
                log.append(("f", x))
                if x == -1 and stage == "f":
                    raise failure
                return x

            try:
                candidate.run(prepare, finish, items)
            except Exception as error:
                if type(failure) is StopIteration:
                    assert type(error) is RuntimeError
                else:
                    assert error is failure
            else:
                raise AssertionError("callback error lost")
            expected = [pair for x in previous for pair in (("p", x), ("f", x))]
            expected.append(("p", -1))
            if stage == "f":
                expected.append(("f", -1))
            assert log == expected


def _hot_failure():
    # The first text key following many byte keys must reach finish even
    # when its spelling matches. No later item may have been prepared.
    for failure in (StopIteration("stop"), KeyError("missing")):
        seen = []

        def prepare(i):
            seen.append(i)
            return b"head" if i < 100 else "head"

        def finish(value):
            if type(value) is str:
                raise failure
            return 0

        try:
            candidate.run(prepare, finish, tuple(range(800)))
        except Exception as error:
            if type(failure) is StopIteration:
                assert type(error) is RuntimeError
            else:
                assert error is failure
        else:
            raise AssertionError("hot lookup hid a different type")
        assert seen == list(range(101))


def main():
    _plain()
    _reuse()
    _mixed()
    _hot_failure()
    _failures((-1,), ())
    _failures((-1,) * 90, ())
    _failures((6, 7) * 30 + (-1, 8), (6, 7))
    for point in (0, 31, 32, 389, 511, 512, 900):
        items = tuple(range(point)) + (-1,) + tuple(range(1000, 1600))
        _failures(items, range(point))
    print("Ordered mapping, bounded reuse, mixed types and failures passed.")


if __name__ == "__main__":
    main()
