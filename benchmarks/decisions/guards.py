"""Outside-clock input, reply, per-setting and opaque-policy checks."""
import gc
import operator
from weakref import ref

from controls import MAXIMUM


class Invalid(ValueError):
    """A bounded contract diagnostic."""


def need(ok, why):
    if not ok:
        raise Invalid(why)


def shape(tree):
    """Return leaf count and byte volume. String volume uses UTF-8 with surrogatepass."""
    count = volume = 0
    todo = [tree]
    while todo:
        x = todo.pop()
        kind = type(x)
        if kind is tuple:
            todo.extend(x)
            continue
        count += 1
        if kind is int:
            need(x.bit_length() <= 63, "integer width")
        elif kind is bytes:
            volume += len(x)
        elif kind is str:
            volume += len(x.encode("utf-8", "surrogatepass"))
        else:
            need(kind is bool or x is None, "scalar type")
    return count, volume


def case(item):
    need(type(item) is tuple and len(item) == 2, "case pair")
    data, xs = item
    leaves, volume = shape(data)
    need(leaves <= 20_000 and volume <= 250 * 1024, "input size")
    need(type(xs) is tuple and 96 <= len(xs) <= 384 and
         all(type(x) is int and 0 <= x <= MAXIMUM for x in xs), "setting domain")


def same(a, b):
    """Strict structural equality. Ordinary equality confuses 0 and False."""
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def forbidden(*args):
    raise TypeError("unsupported operation")


def comparison(op):
    def compare(self, other):
        need(type(other) is int, "comparison bound type")
        return op(object.__getattribute__(self, "_value"), other)
    return compare


class Witness:
    """No numeric conversions, attributes, truth test, hash or output."""
    __slots__ = ("_value",)

    def __init__(self, x):
        object.__setattr__(self, "_value", x)

    __getattribute__ = __setattr__ = __bool__ = __hash__ = __str__ = __repr__ = forbidden
    __lt__, __le__, __gt__, __ge__, __eq__, __ne__ = map(
        comparison, (operator.lt, operator.le, operator.gt, operator.ge, operator.eq, operator.ne))


class AtSetting(Exception):
    """Only the zero-based position and a bounded category enter the record."""

    def __init__(self, i, why):
        self.i = i
        self.why = why


def oracle(app, data, xs):
    """Check the solver on every setting with ordinary integers and opaque witnesses."""
    ordinary = app.prepare(data)
    observed = app.prepare(data)
    answers = []
    total = 0
    for i, x in enumerate(xs):
        try:
            value = app.reference(data, x)
            leaves, _ = shape(value)
            total += leaves
            need(leaves <= 1024 and total <= 200_000, "reply bounds")
            plain = ordinary(x)
            other = observed(Witness(x))
        except (Exception, SystemExit) as exc:
            raise AtSetting(i, str(exc) if type(exc) is Invalid else type(exc).__name__) from exc
        if not same(plain, value):
            raise AtSetting(i, "direct-mismatch")
        if not same(other, value):
            raise AtSetting(i, "witness-mismatch")
        answers.append(value)
    return answers


class Token:
    __slots__ = ("value", "__weakref__")
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden

    def __init__(self, value):
        self.value = value


def policy(make):
    """Exercise all six relations, disjoint regions, opaque results and the retention limit."""
    high = 1 << 180
    xs = (1, 7, 2, 4, 7, 6, 8, 9, 0, MAXIMUM, 5, 0, MAXIMUM-1)
    xs += tuple(range(20)) + tuple(reversed(range(20)))

    def trace(x):
        k = 6 if x < 9 else 14
        return (x < k, x <= k, x > k, x >= k, x == k, x != k,
                7 < x, 7 <= x, 7 > x, 7 >= x, 7 == x, 7 != x,
                -high <= x < high, MAXIMUM == x, 0 == x)

    def splits(x):
        if 7 != x:
            return False if x == 9 else None
        return 0

    def wrap(x):
        return Token(trace(x))

    first, second = make(wrap), make(splits)
    saved = []
    for i, x in enumerate(xs):
        answer = first(x)
        if type(answer) is not Token or answer.value != trace(x):
            raise AtSetting(i, "opaque")
        if not same(second(x), splits(x)):
            raise AtSetting(i, "hole")
        saved.append((x, answer))
    for x, answer in saved:
        need(answer.value == trace(x), "stale reply")

    refs = []

    def unique(x):
        left, right = 0, 511
        while left < right:
            m = (left + right) // 2
            if x <= m:
                right = m
            else:
                left = m + 1
        value = Token(left)
        refs.append(ref(value))
        return value

    fn = make(unique)
    for i in range(310):
        x = (i * 37) % 512
        item = fn(x)
        if type(item) is not Token or item.value != x:
            raise AtSetting(i, "many-answers")
        del item
        if i in (128, 256, 309):
            gc.collect()
            need(sum(r() is not None for r in refs) <= 128, "retained answers")
