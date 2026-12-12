"""Black-box checks for a factory returning a fixed-label scalar JSON writer."""
from decimal import Decimal
from enum import IntEnum
from fractions import Fraction
import json
from pathlib import Path
import sys

LIMIT = 10**18
SPECIAL = ("\U00010000", "\ue000", "\ud800\udc00", "\0")
GOLDEN = b'[["\\u0000",3],["\\ud800\\udc00",2],["\\ue000",1],["\\ud800\\udc00",0]]\n'
TEXT = SPECIAL + ("", "null", "0", "\ud800", "\udfff", "\udbff\udfff", "\U0010ffff",
                  "é", "e\u0301", '"\\', "\\u0000", "\u2028\u2029", "".join(map(chr, range(128))))
GOOD = TEXT + (None, 0, 1, -1, -LIMIT, LIMIT, 1 - LIMIT, LIMIT - 1)
WIDTHS = (0, 1, 2) + tuple(k + d for k in (8, 16, 32, 64, 128, 256) for d in (-1, 0, 1))


def oracle(names, values):
    table = dict(zip(names, values, strict=True))
    rows = [[k, table[k]] for k in sorted(table)]
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def touched(*args, **kwargs):
    raise AssertionError("used a rejected object's protocol")


class BadTuple(tuple):
    __getitem__ = __len__ = __iter__ = __eq__ = __ne__ = touched


class BadText(str):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __str__ = encode = touched


class BadInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = __str__ = touched


class StrictIdentity(type):
    __eq__ = __ne__ = __hash__ = touched


class UserInt(int, metaclass=StrictIdentity):
    pass


class UserText(str, metaclass=StrictIdentity):
    pass


class LooksLikeInt:
    __class__ = property(lambda self: int)
    __eq__ = __ne__ = touched


class Flag(IntEnum):
    ONE = 1


class Checks:
    def __init__(self, factory):
        self.factory = factory
        self.safe = self.trusted = self.errors = 0

    def reject(self, error, call, arg):
        try:
            call(arg)
        except error:
            self.errors += 1
        else:
            raise AssertionError(f"expected {error.__name__} from {call}")

    def send(self, obj, names, values, trusted=False):
        expected = oracle(names, values)
        if trusted:
            actual = obj.encode_trusted(values)
            self.trusted += 1
        else:
            actual = obj.encode(values)
            self.safe += 1
        if type(actual) is not bytes or actual != expected:
            raise AssertionError((len(names), trusted, self.safe, self.trusted))
        return actual, expected


def shapes(c):
    for names in (None, [], "a", b"a", iter(["a"]), BadTuple(("a",)),
                  (0,), (False,), (None,), (b"a",), (UserText("x"),), ("a", BadText("a"))):
        c.reject(TypeError, c.factory, names)
    long = "name/" + "q" * 4096
    for names in (("", ""), (long, "other", ("!" + long)[1:]), ("é", "e\u0301", "é")):
        c.reject(ValueError, c.factory, names)
    for names in ((), ("one",), ("c", "a", "b")):
        obj = c.factory(names)
        row = (0,) * len(names)
        for method in (obj.encode, obj.encode_trusted):
            for wrong in (row + (0,), row[:-1] if row else (0, 1)):
                c.reject(ValueError, method, wrong)
                c.send(obj, names, row)
            for wrong in (None, list(row), iter(row), "x" * len(row), bytes(len(row)), BadTuple(row)):
                c.reject(TypeError, method, wrong)
                c.send(obj, names, row, trusted=True)


def invalid_edits(c):
    # Several rejected replacements are numerically equal to a cached legal value.
    wrong_types = ((0, False), (1, True), (1, 1.0), (0, -0.0), (1, 1 + 0j),
                   (1, Decimal(1)), (1, Fraction(1)), (1, Flag.ONE), (1, BadInt(1)),
                   (1, UserInt(1)), ("x", UserText("x")),
                   ("x", BadText("x")), (1, LooksLikeInt()), (None, []), (None, {}),
                   (None, ()), ("x", b"x"), ("x", bytearray(b"x")), (None, object()),
                   (0, float("nan")), (0, float("inf")))
    invalid = [(a, b, TypeError) for a, b in wrong_types]
    invalid += [(LIMIT, LIMIT + 1, ValueError), (-LIMIT, -LIMIT - 1, ValueError)]
    names = TEXT[::-1]
    obj = c.factory(names)
    for i in range(len(names)):
        for original, bad, error in invalid:
            if i == 0:
                obj.clear()
                c.reject(error, obj.encode, (bad,) + (None,) * (len(names) - 1))
            before = (0,) * i + (original,) + (0,) * (len(names) - i - 1)
            held, expected = c.send(obj, names, before, trusted=True)
            c.reject(error, obj.encode, before[:i] + (bad,) + before[i + 1:])
            c.send(obj, names, before)
            # Many legal edits surround the error. Exercise recovery in both modes.
            after = ("new",) * i + (original,) + ("new",) * (len(names) - i - 1)
            c.reject(error, obj.encode, after[:i] + (bad,) + after[i + 1:])
            c.send(obj, names, before, trusted=True)
            c.send(obj, names, after)
            c.send(obj, names, before)
            if held != expected:
                raise AssertionError("held reply changed during error recovery")


def rows(n):
    base = tuple(range(n))
    yield base
    yield base
    yield tuple(list(base))
    work = list(base)
    for i in range(n):
        if n <= 33 or i % 8 in (0, 7) or i == n - 1:
            work[i] = None
            yield tuple(work)
            work[i] = i
            yield base
    for turn in range(len(GOOD)):
        yield tuple(GOOD[(i + turn) % len(GOOD)] for i in range(n))
    yield (None,) * n
    yield base


def streams(c):
    for n in WIDTHS:
        names = (TEXT + tuple(f"index/{i:04d}" for i in range(n)))[:n]
        reverse = names[::-1]
        left, right = c.factory(names), c.factory(reverse)
        held = []
        for step, row in enumerate(rows(n)):
            a = c.send(left, names, row, trusted=step % 2 == 1)
            if step % 11 == 0:
                held.append(a)
                left.clear()
                left.clear()
            c.send(right, reverse, row, trusted=step % 2 == 0)
        left.clear()
        right.clear()
        if any(got != original for got, original in held):
            raise AssertionError("a retained reply changed")


def strings(c):
    if oracle(SPECIAL, range(4)) != GOLDEN:
        raise AssertionError("literal JSON spelling or label order")
    obj = c.factory(SPECIAL)
    huge = "z" * (2**18)
    equal = ("!" + huge)[1:]
    near = huge[:-1] + "\0"
    held = []
    for row in (tuple(range(4)), SPECIAL, (SPECIAL[2], SPECIAL[1], SPECIAL[0], SPECIAL[3]),
                (huge, huge, None, 0), (equal, equal, None, 0), (equal, near, None, 0),
                (huge, huge, None, 0), tuple(range(4))):
        held.append(c.send(obj, SPECIAL, row, trusted=len(held) % 2 == 1))
    obj.clear()
    c.send(obj, SPECIAL, (None,) * 4)
    if any(got != original for got, original in held):
        raise AssertionError("held Unicode or large reply changed")


def check(factory):
    c = Checks(factory)
    shapes(c)
    invalid_edits(c)
    streams(c)
    strings(c)
    print(f"Matched {c.safe:,} checked and {c.trusted:,} trusted replies."
          f" Verified {c.errors:,} rejections and {len(WIDTHS)} stream widths.")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from speedups import FixedRows
    check(FixedRows)
