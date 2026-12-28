"""Small adversarial checks independent of any benchmark application."""
from dataclasses import dataclass
from random import Random


def need(ok):
    if not ok:
        raise ValueError("interval contract mismatch")


@dataclass(frozen=True, eq=False, slots=True, repr=False)
class Box:
    value: object
    __hash__ = None

    def invalid(self, *args):
        raise TypeError("opaque value")

    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = __lt__ = invalid


def number(item):
    if type(item) is Box:
        return item.value
    if type(item) is bool:
        return 971 if item else 619
    if item is None:
        return 421
    return item


def tick(item, offset, state, states):
    value = number(item)
    token = (state, offset, value)
    return (state*7 + offset*13 + value*3) % states, token


def word(tokens):
    return len(tokens), tuple(tokens[:2]), tuple(tokens[-2:])


def concatenate(left, right):
    a, first, last = left.value
    b, start, end = right.value
    return Box((a + b, (first + start)[:2], (last + end)[-2:]))


def repeated(item, index, count, state, states):
    # Independent oracle by eventual periodicity. No binary lifting.
    seen, vertices, tokens = {}, [], []
    while len(tokens) < count and state not in seen:
        seen[state] = len(tokens)
        vertices.append(state)
        state, token = tick(item, index, state, states)
        tokens.append(token)
    if len(tokens) == count:
        return state, word(tokens)
    first = seen[state]
    length = len(tokens) - first

    def at(n):
        return n if n < first else first + (n - first) % length

    left = tuple(tokens[at(i)] for i in range(min(count, 2)))
    right = tuple(tokens[at(i)] for i in range(max(0, count-2), count))
    return vertices[at(count)], (count, left, right)


def exact(x, y):
    if type(x) is not type(y):
        return False
    if type(x) is tuple:
        return len(x) == len(y) and all(exact(a, b) for a, b in zip(x, y))
    return x == y


def audit(make):
    rng = Random(2)
    for n, width, states in ((0, 3, 2), (1, 128, 1), (17, 1, 5), (39, 4, 1),
                             (131, 7, 13), (641, 64, 3), (518, 128, 2)):
        reference = [Box(i*7 % 29) for i in range(n)]
        identity = Box(word([]))
        work = 0

        def scan(piece, pos, state):
            nonlocal work
            need(type(piece) is tuple and piece and type(pos) is int and type(state) is int
                 and 0 <= pos <= n-len(piece) and 0 <= state < states)
            work += len(piece)
            if work > 500000:
                raise ValueError("excessive work on bounded checks")
            tokens = []
            for offset, item in enumerate(piece, pos):
                state, token = tick(item, offset, state, states)
                tokens.append(token)
            return state, Box(word(tokens))

        items = tuple(reference)
        engine = make(items, scan, concatenate, identity, width=width, states=states)
        other = make(items, scan, concatenate, identity, width=width, states=states)
        held = []

        def inspect(got, expected):
            need(type(got) is tuple and len(got) == 2 and type(got[1]) is Box)
            need(exact((got[0], got[1].value), expected))

        def query(lo, hi, state=0, parallel=False):
            target = other if parallel else engine
            piece = items[lo:hi] if parallel else tuple(reference[lo:hi])
            want = scan(piece, lo, state) if piece else (state, identity)
            got = target.query(lo, hi, state)
            expected = (want[0], want[1].value)
            inspect(got, expected)
            held.append((got, expected))

        def repeat(i, count, state=0):
            got = engine.repeat(i, count, state)
            expected = repeated(reference[i], i, count, state, states)
            inspect(got, expected)
            held.append((got, expected))

        query(0, n)
        query(n, n, states-1)
        need(engine.replace(()) is None)
        if n:
            for j in range(48):
                hot = (j*width) % n
                incoming = j % states
                query(0, n, incoming)
                start = rng.randrange(n)
                query(start, rng.randrange(start, n+1), incoming)
                query(max(0, n-2*width-1), n, incoming)
                count = (0, 1, 3, 64, 65, 12345, (1 << 63)-1)[j % 7]
                repeat(hot, count, incoming)
                if j % 3 == 0:
                    edit = ((hot, Box(-1)), (n-1, Box(j)), (hot, (1, True, None, False)[j % 4]))
                    need(engine.replace(edit) is None)
                    for i, item in edit:
                        reference[i] = item
                    repeat(hot, count, incoming)
                    query(0, n, incoming)
                    query(0, n, incoming, True)
                if j % 13 == 9:
                    need(engine.clear() is None)
                    query(0, n)
            # Repeatedly overwrite one physical slot across a type change.
            for item in (True, 1, False, 0, Box(0), Box(3)):
                need(engine.replace(((0, item),)) is None)
                reference[0] = item
                repeat(0, 9)
                query(0, n)
        need(engine.clear() is other.clear() is None)
        for got, wanted in held:
            inspect(got, wanted)


def nullable(make):
    # Null is an actual identity and can be a complete nonempty result.
    def scan(piece, offset, state):
        need(type(piece) is tuple and piece)
        return state, next((x for x in reversed(piece) if x is not None), None)

    def join(a, b):
        return a if b is None else b

    obj = make((None,)*259, scan, join, None)
    need(exact(obj.query(0, 259), (0, None)))
    need(exact(obj.repeat(0, 12345), (0, None)))
    for value in (False, 0, True, 1, None):
        need(obj.replace(((128, value),)) is None)
        need(exact(obj.query(0, 259), (0, value)))
        need(exact(obj.repeat(128, 17), (0, value)))
