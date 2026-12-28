"""Replay two ordered applications against two previously inspected modules."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def forbidden(self, *args):
        raise AssertionError('unexpected operation on an opaque value')

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __setattr__ = __delattr__ = forbidden


def exact(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(exact(a, b) for a, b in zip(x, y))
    return x == y


def verify(pair, expected, empty, context):
    if type(pair) is not tuple or len(pair) != 2 or type(pair[1]) is not Opaque:
        raise AssertionError((context, 'bad reply shape', type(pair)))
    if empty is not None and pair[1] is not empty:
        raise AssertionError((context, 'did not return supplied identity'))
    value = pair[0], pair[1].value
    if not exact(value, expected):
        raise AssertionError((context, 'expected', expected, 'received', value))


def replay(base, make, name, values, states, width, scan, join, zero, oracle, script):
    items = tuple(map(Opaque, values))
    live = list(items)
    identity = Opaque(zero)
    args = items, scan, join, identity
    engines = (base(*args, states=states, width=width),
               make(base, *args, states=states, width=width))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for step, request in enumerate(script(live), 1):
        op, *args = request
        counts[op] += 1
        if op == 'replace':
            for i, item in args[0]:
                live[i] = item
        elif op != 'clear':
            expected = oracle(live, op, *args)
            is_empty = args[0] == args[1] if op == 'query' else args[1] == 0
            empty = identity if is_empty else None
        for who, engine in zip(('reference', 'candidate'), engines):
            context = name, step, who, op, args
            try:
                reply = getattr(engine, op)(*args)
            except Exception as error:
                raise AssertionError((context, 'call failed')) from error
            if op in ('replace', 'clear'):
                if reply is not None:
                    raise AssertionError((context, 'mutator returned a value'))
            else:
                verify(reply, expected, empty, context)
                saved.append((reply, expected, empty, context))
    for record in saved:
        verify(*record)
    print(name, counts, 'saved replies rechecked across both engines', len(saved))


# Daily purchases earn stamps, with double stamps on every seventh day.
# Track total charges and the sum of all running balances in cents.
def card_scan(piece, offset, q):
    charge = exposure = 0
    for day, item in enumerate(piece, offset):
        units = item.value
        if units:
            q += units * (2 if day % 7 == 6 else 1)
            charge += 250 * units
            if q >= 12:
                charge -= 75
                q -= 12
        elif q:
            q -= 1
        exposure += charge
    return q, Opaque((len(piece), charge, exposure))


def card_join(a, b):
    m, x, u = a.value
    n, y, v = b.value
    return Opaque((m + n, x + y, u + v + n*x))


def card_oracle(data, op, i, n, q):
    if op == 'query':
        cash = exposure = 0
        for j in range(i, n):
            x = data[j].value
            stamps = x + x * ((j + 1) % 7 == 0)
            coupons, q = divmod(q + stamps if x else max(0, q-1), 12)
            cash += 250*x - 75*coupons
            exposure += cash
        return q, (n-i, cash, exposure)
    x = data[i].value
    if not x:
        return max(0, q-n), (n, 0, 0)
    gain = x + x * ((i + 1) % 7 == 0)
    redeemed, end = divmod(q + gain*n, 12)
    # The cumulative redemption count at visit j is floor((q+gain*j)/12).
    # Every twelfth visit adds exactly gain to that count.
    coupon_days = 0
    for j in range(1, min(12, n)+1):
        m = (n-j)//12 + 1
        coupon_days += m*((q + gain*j)//12) + gain*m*(m-1)//2
    return end, (n, 250*x*n - 75*redeemed, 125*x*n*(n+1) - 75*coupon_days)


def purchases(data):
    rng = Random(1)
    for week in range(24):
        i = (week * 7) % (len(data)-6)
        q = rng.randrange(12)
        yield 'query', i, i+7, q
        yield 'query', 0, len(data), q
        yield 'repeat', i+6, 30, q
        yield 'repeat', i, 7, q
        yield 'replace', ((i, Opaque(5)), (i+6, Opaque(2)), (i, Opaque(week % 6)))
        yield 'repeat', i+6, 30, q
        yield 'query', i, i+7, q
        if week % 6 == 5:
            yield 'clear',
    yield 'replace', ((0, Opaque(0)), (6, Opaque(5)), (9, Opaque(1)))
    for i in (0, 6, 9):
        for q in (5, 11, 0, 4, 1, 9, 3, 2, 7, 6, 8, 10):
            for n in (7, 12, 13, 1, 0, 3, 11, 2**52 + 17, 2**63 - 1):
                yield 'repeat', i, n, q
    yield 'query', 0, 0, 3
    yield 'clear',
    # Three disjoint cycles per day force the repetition budget to roll over.
    yield 'replace', tuple((i, Opaque(4)) for i in range(len(data)))
    for i in range(len(data)):
        for q in range(3):
            yield 'repeat', i, 2**63 - 1, q
    for i in (0, len(data)-1):
        yield 'repeat', i, 2**63 - 1, 0
        yield 'replace', ((i, Opaque(1)), (i, data[i]))
        yield 'repeat', i, 2**63 - 1, 0
        yield 'replace', ((i, Opaque(1)),)
        yield 'repeat', i, 2**63 - 1, 0
    yield 'clear',


# A dispatch manifest preserves every stop, parcel count and priority flag.
def manifest_scan(piece, offset, state):
    return state, Opaque(tuple((i, x.value, x.value > 7)
                               for i, x in enumerate(piece, offset)))


def manifest_join(left, right):
    return Opaque(left.value + right.value)


def manifest_oracle(data, op, i, n):
    positions = range(i, n) if op == 'query' else (i,) * n
    return 0, tuple((j, data[j].value, data[j].value >= 8) for j in positions)


def dispatches(data):
    n, w = len(data), 19
    yield 'query', 0, n
    # Reuse each partial edge at different split points and exceed 256 windows.
    for left in range(20):
        for right in (59, 61, 75, 80, 93, 99, 115, 123, 134, 147, 153, 174, 190, n):
            yield 'query', left, right
    yield 'replace', ()
    for pivot in (4, 10, 0, 5):
        start = w * pivot
        end = min(n, start+w)
        for turn in range(5):
            pos = start + turn
            yield 'repeat', pos, 3
            yield 'replace', ((pos, data[pos]), (pos, Opaque(0)),
                              (pos, Opaque(20+turn)), (end-1, Opaque(10+turn)))
            yield 'query', 0, n
            yield 'repeat', pos, 3
            # Probe both sides, the full block and slices entering it partway.
            for lo, hi in ((0, start), (end, n), (0, end), (start, n),
                           (pos, n), (0, pos+1), (2, n-3), (1, n-1),
                           (w, n-w), (0, n), (start, end), (pos, pos)):
                yield 'query', lo, hi
    yield 'replace', tuple((w*i, Opaque(i)) for i in range(6))
    for step in range(14):
        yield 'query', step, n-step
    yield 'repeat', 0, 0
    yield 'clear',
    yield 'query', 0, n
    yield 'query', 1, n-1
    yield 'clear',


if __name__ == '__main__':
    _, reference, target = argv
    base = load('reference_interval', reference).Interval
    make = load('tested_candidate', target).make
    replay(base, make, 'purchases', [i % 6 for i in range(59)], 12, 5,
           card_scan, card_join, (0, 0, 0), card_oracle, purchases)
    replay(base, make, 'dispatches', [i % 11 for i in range(197)], 1, 19,
           manifest_scan, manifest_join, (), manifest_oracle, dispatches)
    print('PASS')
