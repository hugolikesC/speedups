"""Three small associative domains and independent references for valid interval calls."""
from itertools import groupby
from operator import itemgetter

LAWS = ("dye", "bands", "last")
MAX = (1 << 63) - 1
PLAIN = (None, False, 0, True, 1, -1, -2, 10**25)
COLORS = tuple(range(5))
CAP = 7


class Forbidden(Exception):
    """An opaque object was probed outside of the domain operations."""


class Excess(Exception):
    """A safety cutoff was reached. This is not an incorrect-answer finding."""


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def hidden(self, *args):
        raise Forbidden()

    __setattr__ = __delattr__ = __repr__ = __str__ = __bool__ = __eq__ = __ne__ = hidden


def atoms():
    return PLAIN + tuple(Opaque(j) for j in range(8, 12))


def symbol(x):
    if type(x) is Opaque:
        return x.value
    if x is None:
        return 0
    if type(x) is bool:
        return 1 + 2*int(x)
    return {0: 2, 1: 4, -1: 5, -2: 6, 10**25: 7}[x]


def step(x, index, state, s, salt):
    # A small stateful transducer. The token records the pre-transition state.
    code = (state*3 + index + 2*x + salt) % 5
    alert = ((state + 2*index + x + salt) % 3, index, state, x)
    return ((3+x)*state + 7*index + x + salt) % s, (code, alert)


def dye(shade, token):
    code, (quality, index, state, _) = token
    return code if shade == quality else (shade + 1 + state + index) % 5


def callbacks(case, lane):
    """Callbacks consume data atoms. The answer oracle below uses raw integer codes."""
    s, salt, law = case["states"], case["salt"] + 3*lane, case["law"]
    n = len(case["items"])
    neutral = Opaque(COLORS) if law == "dye" else None
    remaining = 1_500_000

    def scan(piece, index, state):
        nonlocal remaining
        if not (type(piece) is tuple and piece and type(index) is int and type(state) is int
                and 0 <= index <= n-len(piece) and 0 <= state < s):
            raise Forbidden()
        remaining -= len(piece)
        if remaining < 0:
            raise Excess()
        value = neutral
        for pos, raw in enumerate(piece, index):
            x = symbol(raw)
            state, token = step(x, pos, state, s, salt)
            hue, alert = token
            if law == "last":
                if x % 8:
                    value = PLAIN[x % 8]
            elif law == "bands":
                value = join(value, Opaque((1, 1, hue, hue, alert)))
            else:
                value = Opaque(tuple(dye(c, token) for c in value.value))
        return state, value

    def join(a, b):
        nonlocal remaining
        remaining -= 1
        if remaining < 0:
            raise Excess()
        if law == "dye":
            return Opaque(tuple(b.value[c] for c in a.value))
        if b is None:
            return a
        if a is None or law == "last":
            return b
        n1, count1, first, last, best = a.value
        n2, count2, start, end, other = b.value
        # A nonempty appended word cannot reduce the number of bands.
        return Opaque((min(CAP, n1+n2), min(CAP, count1+count2-(last == start)),
                       first, end, other if other[0] > best[0] else best))

    return scan, join, neutral


def tiny_orbit(first, count, advance):
    """Independent eventual-cycle shortcut on one state or (state, color)."""
    order, at = [], {}
    x = first
    while len(order) < count:
        if x in at:
            begin = at[x]
            return order[begin + (count-begin) % (len(order)-begin)]
        at[x] = len(order)
        order.append(x)
        x = advance(x)
    return x


def from_tokens(law, tokens):
    if law == "dye":
        result = []
        for start in COLORS:
            shade = start
            for token in tokens:
                shade = dye(shade, token)
            result.append(shade)
        return tuple(result)
    if not tokens:
        return None
    if law == "last":
        for _, (_, _, _, x) in reversed(tokens):
            if x % 8:
                return PLAIN[x % 8]
        return None
    runs = sum(1 for _ in groupby(tokens, key=itemgetter(0)))
    best = max((t[1] for t in tokens), key=itemgetter(0))
    return min(CAP, len(tokens)), min(CAP, runs), tokens[0][0], tokens[-1][0], best


def repeated(law, code, index, count, state, s, salt):
    def advance(q):
        return step(code, index, q, s, salt)

    if law == "dye":
        def next_pair(pair):
            dest, token = advance(pair[0])
            return dest, dye(pair[1], token)
        answers = [tiny_orbit((state, shade), count, next_pair) for shade in COLORS]
        return answers[0][0], tuple(pair[1] for pair in answers)
    if law == "last":
        end = tiny_orbit(state, count, lambda q: advance(q)[0])
        return end, PLAIN[code % 8] if count else None

    # In the periodic tail, at most CAP full copies matter. A nonconstant
    # period already saturates the band count. A constant period adds no new band.
    seen, states, tokens = {}, [], []
    while len(tokens) < count:
        if state in seen:
            first = seen[state]
            period = tokens[first:]
            whole, rest = divmod(count-first, len(period))
            state = states[first+rest]
            tokens = tokens[:first] + period*min(CAP, whole) + period[:rest]
            break
        seen[state] = len(tokens)
        states.append(state)
        state, value = advance(state)
        tokens.append(value)
    return state, from_tokens(law, tokens)


def reference(case):
    lists = [list(case["items"]) for _ in range(case["lanes"])]
    law, states = case["law"], case["states"]
    expected = []
    for lane, op, *args in case["ops"]:
        data, salt = lists[lane], case["salt"] + 3*lane
        if op in ("edit", "clear"):
            if op == "edit":
                for i, value in args[0]:
                    data[i] = value
            expected.append(None)
            continue
        i, j = args[:2]
        state = args[2] if len(args) == 3 else 0
        if op == "repeat":
            expected.append(repeated(law, data[i], i, j, state, states, salt))
        else:
            tokens = []
            for pos in range(i, j):
                state, token = step(data[pos], pos, state, states, salt)
                tokens.append(token)
            expected.append((state, from_tokens(law, tokens)))
    return expected
