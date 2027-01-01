"""Audit ordered display-palette changes with a separate pixel renderer."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Sealed:
    """The engine can keep this value but cannot compare or hash it."""
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def reject(self, *args):
        raise AssertionError("access to an opaque value")

    __eq__ = __ne__ = __bool__ = __lt__ = __getitem__ = __iter__ = reject
    __getattribute__ = __setattr__ = __delattr__ = reject


def read(box):
    return object.__getattribute__(box, "payload")


SHADES = tuple(range(8))


def callbacks(phases, share):
    identity = Sealed(SHADES)
    fills = tuple(Sealed((i,) * 8) for i in SHADES)

    def join(left, right):
        a, b = read(left), read(right)
        out = tuple(b[i] for i in a)
        if share:
            if out == a:
                return left
            if out == b:
                return right
            if out == SHADES:
                return identity
            if out == (out[0],) * 8:
                return fills[out[0]]
        return Sealed(out)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        image = identity
        for index, item in enumerate(piece, offset):
            op, arg, mode = read(item)
            ink = (arg + state + index) % 8
            if op == "shift":
                effect = SHADES[ink:] + SHADES[:ink]
            elif op == "mirror":
                effect = tuple((ink - i) % 8 for i in SHADES)
            elif op == "fill":
                effect = (ink,) * 8
            elif op == "fade":
                effect = (0,) + SHADES[:-1]
            else:
                effect = SHADES
            image = join(image, Sealed(effect))
            if mode == 1:
                state = (state + 1) % phases
            elif mode == 2:
                state //= 2
            elif mode == 3:
                state = 0
        return state, image

    return scan, join, identity


def pixel(code, index, item, phases):
    """One scalar pixel with its phase, without using the palette callbacks."""
    q, value = divmod(code, 8)
    op, arg, mode = item
    level = arg + index + q
    if op == "shift":
        value += level
    elif op == "mirror":
        value = level - value
    elif op == "fill":
        value = level
    elif op == "fade":
        value = max(0, value - 1)
    q = (q, (q + 1) % phases, q >> 1, 0)[mode]
    return 8 * q + (value & 7)


def expected(data, phases, kind, args):
    i, j, q = args
    codes = [q * 8 + x for x in SHADES]
    if kind == "query":
        for at in range(i, j):
            codes = [pixel(c, at, data[at], phases) for c in codes]
    else:
        # Square the full finite mapping on (phase, pixel) for long repeats.
        step = [pixel(c, i, data[i], phases) for c in range(8 * phases)]
        while j:
            if j & 1:
                codes = [step[c] for c in codes]
            j >>= 1
            if j:
                step = [step[c] for c in step]
    assert len({c // 8 for c in codes}) == 1
    return codes[0] // 8, tuple(c % 8 for c in codes)


def typed(answer):
    if answer is None:
        return None
    if type(answer) is not tuple or len(answer) != 2:
        raise AssertionError("expected an exact pair")
    q, image = answer
    if type(q) is not int or type(image) is not Sealed:
        raise AssertionError("wrong state or contribution type")
    values = read(image)
    if type(values) is not tuple or any(type(i) is not int for i in values):
        raise AssertionError("wrong palette type")
    return q, values


def edit(*changes):
    return "replace", (changes,)


def ordinary():
    # A preview with a changing phase, clipped ranges and repeated effects.
    yield "query", (0, 77, 11)
    yield "query", (6, 6, 5)
    for i in range(16):
        lo = (7 * i) % 38
        at = lo + 6
        yield "query", (lo, 77 - i, i % 12)
        yield "repeat", (at, i, (3 * i) % 12)
        yield edit((at, ("fill", 1, 0)), (76, ("shift", i, 1)),
                   (at, ("mirror", i, i % 4)))
        yield "repeat", (at, 19, (5 * i) % 12)
        yield "query", (0, 77, 8)
        if i % 5 == 2:
            yield "clear", ()
    # A neutral right block advances the phase by six. The contribution
    # can be reused by identity, but the left block's end state cannot.
    holds = tuple((j, ("hold", 0, int(j >= 6))) for j in range(1, 12))
    yield edit((0, ("shift", 1, 0)), *holds)
    yield "query", (0, 12, 0)
    yield "query", (0, 12, 6)
    for mode, op in enumerate(("fade", "mirror", "shift", "hold")):
        yield edit((34, (op, 3, mode)))
        for q in (11, 5, 0):
            for count in (0, 7, 8, 12, 13, (1 << 63) - 1, 3, (1 << 43) + 15):
                yield "repeat", (34, count, q)


def adversarial():
    # 45 blocks of width 3, including a clipped end. Blocks 25 and 26
    # are adjacent but live at different depths in the complete tree.
    yield "query", (0, 134, 0)
    for i in range(24):
        yield "query", (3 * (23 - i), 3 * (34 + i % 11), 0)
    yield edit((75, ("mirror", 5, 0)), (78, ("shift", 2, 0)))
    yield "query", (0, 134, 0)
    for i in range(7):
        yield edit((76, ("fill", 7, 0)), (78, ("mirror", i, 0)),
                   (133, ("shift", 3 - i, 0)), (76, ("shift", i, 0)))
        yield "query", (75, 78, 0)
        yield "query", (72, 78, 0)
        yield "query", (78, 90, 0)
        yield edit((77, ("mirror", 4 + i, 0)))
        yield "query", (0, 134, 0)
        yield "query", (1, 103, 0)
        yield edit((104, ("shift" if i % 2 else "fill", i, 0)))
        yield "query", (0, 134, 0)
    yield edit()
    yield "clear", ()
    # Learn crossings on a partial tree, including the final short leaf.
    for i in range(21):
        yield "query", (3 * (21 - i) + 1, 134, 0)
    yield edit((78, ("shift", 2, 0)), (76, ("mirror", 3, 0)))
    yield "query", (4, 134, 0)
    yield edit((78, ("shift", 2, 0)))
    yield "query", (4, 134, 0)
    yield "query", (0, 134, 0)
    for i in range(134):
        yield "repeat", (i, 1 + (i % 9), 0)
    yield edit((0, ("fade", 0, 0)))
    for count in range(132):
        yield "repeat", (0, count, 0)
    yield "repeat", (0, (1 << 63) - 1, 0)
    yield edit((0, ("hold", 0, 0)), (0, ("shift", 1, 0)))
    yield "repeat", (0, (1 << 63) - 1, 0)
    yield "query", (0, 134, 0)


def run(base, make, program, n, width, phases, share):
    data = [("shift" if i % 3 else "mirror", 1 + i % 5, i % 2) for i in range(n)]
    if program is adversarial:
        data[104] = ("fill", 0, 0)
    # The second pass also aliases identical commands at distinct offsets.
    tokens = {}

    def token(item):
        if not share:
            return Sealed(item)
        if item not in tokens:
            tokens[item] = Sealed(item)
        return tokens[item]

    args = (tuple(map(token, data)),) + callbacks(phases, share)
    engines = (base(*args, width=width, states=phases),
               make(base, *args, width=width, states=phases))
    totals = Counter()
    saved = []
    for number, (kind, params) in enumerate(program(), 1):
        totals[kind] += 1
        where = (program.__name__, share, number, kind, params)
        if kind == "replace":
            for i, item in params[0]:
                data[i] = item
            params = (tuple((i, token(item)) for i, item in params[0]),)
            want = None
        elif kind == "clear":
            want = None
        else:
            want = expected(data, phases, kind, params)
        for name, engine in zip(("reference", "candidate"), engines):
            try:
                answer = getattr(engine, kind)(*params)
                got = typed(answer)
            except Exception as exc:
                raise AssertionError((name, where, "call or type failure")) from exc
            if got != want:
                raise AssertionError((name, where, want, got))
            if want is not None:
                empty = params[1] == (params[0] if kind == "query" else 0)
                if empty and answer[1] is not args[-1]:
                    raise AssertionError((name, where, "lost supplied identity"))
                saved.append((name, where, answer, want))
    for name, where, answer, want in saved:
        if typed(answer) != want:
            raise AssertionError((name, "saved", where, want))
    return totals


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("interval_reference", original).Interval
    make = load("audited_candidate", candidate).make
    counts = Counter()
    for program, n, w, phases in ((ordinary, 77, 6, 12), (adversarial, 134, 3, 1)):
        for share in (False, True):
            counts.update(run(base, make, program, n, w, phases, share))
    print("PASS per engine", dict(counts), "operations", sum(counts.values()))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 -B audit.py path/to/interval.py path/to/candidate.py")
    main(*sys.argv[1:])
