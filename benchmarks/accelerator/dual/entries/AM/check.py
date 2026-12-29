"""Direct oracle and directed edge cases for the adaptive two-stage map."""

import candidate


def identity(x):
    return x


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for x, y in zip(actual, expected):
        assert type(x) is type(y) and x == y


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    exact(candidate.run(prepare, finish, items), expected)


def shelf(record):
    return record.partition(b"/")[0]


def sign(code):
    return code.decode("ascii").upper() + " shelf"


def examples():
    labels = (b"tea/03", b"cups/12", b"tea/19", b"tea/03")
    wanted = ("TEA shelf", "CUPS shelf", "TEA shelf", "TEA shelf")
    exact(candidate.run(shelf, sign, labels), wanted)
    exact(candidate.run(shelf, sign, labels * 80), wanted * 80)
    exact(candidate.run(shelf, sign, ()), ())
    exact(candidate.run(shelf, sign, (b"tea/01",)), ("TEA shelf",))
    # Same inputs with a different finish must have no results from last time.
    exact(candidate.run(shelf, len, labels * 80), (3, 4, 3, 3) * 80)
    assert hash(-1) == hash(-2)
    collision = (-1, -2, 0, 1 << 190, -2, -(1 << 140)) * 200
    compare(identity, lambda x: x * 3 - 1, collision)
    compare(identity, identity, (-1, -1, -2, -2) * 500)
    for size in (2, 10, 11, 12, 13, 64, 511, 513, 8193):
        compare(lambda x: x + 1, lambda x: -x, tuple(range(size)))
        compare(identity, identity, tuple(i % 3 for i in range(size)))
    # Fill and replace each table, then revisit evicted keys.
    many = tuple(i // 2 for i in range(18000)) + (3, 9, 3, 0)
    compare(lambda x: x + 1, lambda x: x % 19, many)
    compare(lambda x: x // 2, lambda x: str(x), tuple(range(18000)))


def reuse():
    prepared, finished = [], []

    def prepare(x):
        prepared.append(x)
        return x % 13

    def finish(x):
        finished.append(x)
        return (None, False, 0, "", b"")[x % 5]

    unique = tuple(range(8192))
    answer = candidate.run(prepare, finish, unique)
    exact(answer, tuple((None, False, 0, "", b"")[(x % 13) % 5] for x in unique))
    assert prepared == list(unique) and finished == list(range(13))

    prepared.clear()
    finished.clear()
    repeated = tuple(range(8)) * 1024
    exact(candidate.run(prepare, finish, repeated),
          tuple((None, False, 0, "", b"")[x % 5] for x in repeated))
    assert prepared == finished == list(range(8))

    for key in (0, "tag", b"tag"):
        finished.clear()
        exact(candidate.run(identity, lambda x: finish(0), (key,) * 400), (None,) * 400)
        assert finished == [0]

    prepared.clear()
    ends = unique + (0,)
    exact(candidate.run(prepare, identity, ends), tuple(x % 13 for x in ends))
    assert prepared == list(unique)
    finished.clear()
    exact(candidate.run(identity, finish, ends),
          tuple((None, False, 0, "", b"")[x % 5] for x in ends))
    assert finished == list(unique)

    def switch(x):
        return x if x < 4096 else 4096 + x % 4

    finished.clear()
    values = candidate.run(switch, finish, unique)
    exact(values, tuple((None, False, 0, "", b"")[switch(x) % 5] for x in unique))
    assert finished == list(range(4100))
    compare(switch, str, unique[::-1])


def forbidden(*args, **kwargs):
    raise AssertionError("operation on a non-primitive")


class StrictMeta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Sealed(metaclass=StrictMeta):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = __repr__ = forbidden
    __lt__ = __gt__ = __int__ = __bytes__ = forbidden


class NoHash:
    __slots__ = ()
    __hash__ = None
    __eq__ = __bool__ = forbidden


class SpecialText(str):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __hash__ = __bool__ = __int__ = forbidden


class SpecialBytes(bytes):
    __eq__ = __ne__ = __hash__ = __bool__ = __bytes__ = forbidden


def mixed():
    forbidden_keys = (Sealed(), NoHash(), SpecialText("v"), SpecialInt(1), SpecialBytes(b"v"))
    for bad in forbidden_keys:
        calls = []

        def hold(x):
            calls.append(1)
            return x

        result = candidate.run(hold, hold, (bad,) * 600)
        assert len(calls) == 1200 and len(result) == 600
        assert all(type(x) is type(bad) for x in result)
        # A non-primitive answer can still be stored under an eligible key.
        result = candidate.run(identity, lambda x: bad, (1, 1, 2, 1) * 160)
        assert len(result) == 640 and all(type(x) is type(bad) for x in result)

    keys = ("v", "v", b"v", 1, True, 1.0, False, 0, None) + forbidden_keys
    for head in ("v", b"v", 1, True, Sealed()):
        rows = (head, head) + keys * 30 + (head,)
        actual = candidate.run(identity, identity, rows)
        assert type(actual) is tuple and len(actual) == len(rows)
        assert all(type(x) is type(y) for x, y in zip(rows, actual))
        compare(lambda i: rows[i], lambda x: type(x) is int, tuple(range(len(rows))))

    for head, tail in (("v", b"v"), (b"v", "v"), (True, 1), (1, 1.0), (0, False)):
        compare(identity, identity, (head,) * 300 + (tail,))
    compare(identity, float.hex, (0.0, -0.0, -0.0, 0.0) * 120)
    compare(lambda x: -0.0 if x % 2 else 0.0, float.hex, tuple(range(400)))

    seen = []

    def typed(value):
        seen.append(type(value))
        return value

    pattern = (1, "1", b"1", True, 1.0)
    actual = candidate.run(lambda x: pattern[x % 5], typed, tuple(range(400)))
    exact(actual, pattern * 80)
    assert seen.count(int) == seen.count(str) == seen.count(bytes) == 1
    assert seen.count(bool) == seen.count(float) == 80

    def grouped(i):
        number, channel = divmod(i // 2, 3)
        if channel == 0:
            return number
        if channel == 1:
            return str(number)
        return str(number).encode("ascii")

    compare(grouped, identity, tuple(range(19000)))


def errors():
    def stop(value):
        raise StopIteration("stop")

    for prepare, finish in ((stop, identity), (identity, stop)):
        try:
            candidate.run(prepare, finish, (7,) * 64)
        except RuntimeError:
            pass
        else:
            raise AssertionError("constant batch swallowed StopIteration")

    # Fail inside a busy lookup window, after both raw and intermediate hits.
    for error in (StopIteration, KeyError):
        events = []

        def parse(value):
            events.append(value)
            return value // 2

        def format_section(key):
            if key == 9:
                raise error("unknown section")
            return key

        try:
            candidate.run(parse, format_section, (0, 0, 1, 2, 3, 0, 18, 4) * 50)
        except Exception as exc:
            assert type(exc) is (RuntimeError if error is StopIteration else error)
            assert events == [0, 1, 2, 3, 18]
        else:
            raise AssertionError("indexed finish error was lost")

    # Check a tiny direct call, the indexed loop and both unindexed spans.
    for length, index in ((3, 1), (400, 3), (400, 34), (400, 200), (400, 375),
                          (10000, 4301)):
        for stage in ("prepare", "finish"):
            for error in (StopIteration, KeyError, ValueError):
                events = []

                def record(tag, x):
                    events.append((tag, x))
                    if tag == stage and x == index:
                        raise error("broken")
                    return x

                try:
                    candidate.run(lambda x: record("prepare", x),
                                  lambda x: record("finish", x), tuple(range(length)))
                except Exception as exc:
                    expected = RuntimeError if error is StopIteration else error
                    assert type(exc) is expected
                    if error is not StopIteration:
                        assert exc.args == ("broken",)
                else:
                    raise AssertionError("exception lost")
                prefix = [(tag, i) for i in range(index) for tag in ("prepare", "finish")]
                prefix.append(("prepare", index))
                if stage == "finish":
                    prefix.append(("finish", index))
                assert events == prefix


if __name__ == "__main__":
    examples()
    reuse()
    mixed()
    errors()
    print("Passed exact answers, reuse transitions, mixed and hostile types, and error order.")
