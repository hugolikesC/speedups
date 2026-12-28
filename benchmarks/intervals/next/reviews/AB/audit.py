"""Differential checks for trusted interval evaluators with a text preview."""
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


LIMIT = (1 << 63) - 1


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("opaque object used outside its operations")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __len__ = __iter__ = __getitem__ = forbidden


class Key(Opaque):
    __slots__ = ()


class Preview(Opaque):
    __slots__ = ()


def fields(value):
    if type(value) is not Preview:
        raise AssertionError(f"unexpected contribution type {type(value)}")
    return tuple.__getitem__(value, slice(None))


def join(left, right):
    if left is None:
        return right
    if right is None:
        return left
    n, w, x, head, tail = fields(left)
    m, v, y, first, last = fields(right)
    # Translate all right-hand cursor positions by the left advance.
    return Preview((n + m, w + v, x + y + w * m,
                    (head + first)[:3], (tail + last)[-3:]))


def scan(piece, offset, state):
    if (type(piece) is not tuple or not piece or type(offset) is not int
            or type(state) is not int):
        raise AssertionError("invalid scanner arguments")
    advance = cursors = 0
    tags = []
    for pos, token in enumerate(piece, offset):
        if type(token) is not Key:
            raise AssertionError("unexpected key type")
        code = tuple.__getitem__(token, 0)
        if code == 0:
            state ^= 1
        elif code == 1:
            state |= 2
        else:
            upper = state in (1, 2)
            state &= 1
            tags.append((pos, code - 2, upper))
            advance += 4 + (code - 2) % 6 + int(upper)
            cursors += advance
    if not tags:
        return state, None
    return state, Preview((len(tags), advance, cursors,
                           tuple(tags[:3]), tuple(tags[-3:])))


def direct(data, lo, hi, state=0):
    """Interpret raw codes with two switches and keep every cursor position."""
    caps, shift = bool(state % 2), state >= 2
    glyphs = []
    positions = [0]
    for index in range(lo, hi):
        c = data[index]
        if c == 0:
            caps = not caps
        elif c == 1:
            shift = True
        else:
            letter = c - 2
            uppercase = caps != shift
            shift = False
            glyphs.append((index, letter, uppercase))
            width = (4, 5, 6, 7, 8, 9)[letter % 6] + uppercase
            positions.append(positions[-1] + width)
    exit_state = int(caps) + 2 * int(shift)
    if not glyphs:
        return exit_state, None
    return exit_state, (len(glyphs), positions[-1], sum(positions),
                        tuple(glyphs[:3]), tuple(glyphs[-3:]))


def repeated(data, index, count, state=0):
    """The first glyph consumes shift. All subsequent advances are equal."""
    if count == 0:
        return state, None
    c = data[index]
    caps, shift = state % 2, state // 2
    if c == 0:
        return (caps + count) % 2 + 2 * shift, None
    if c == 1:
        return caps + 2, None
    letter = c - 2
    first, rest = bool((caps + shift) % 2), bool(caps)
    step = (4, 5, 6, 7, 8, 9)[letter % 6] + rest
    delta = int(first) - int(rest)
    advance = count * step + delta
    cursors = count * (count + 1) // 2 * step + count * delta

    def tag(i):
        return index, letter, first if i == 0 else rest

    head = tuple(tag(i) for i in range(min(3, count)))
    tail = tuple(tag(i) for i in range(max(0, count - 3), count))
    return caps, (count, advance, cursors, head, tail)


def ordinary():
    data = [2 + (7 * i + i // 9) % 26 for i in range(157)]
    for i in range(1, len(data), 17):
        data[i] = 0
    for i in (2, 10, 21, 44, 109, 142, 156):
        data[i] = 1
    ops = [('query', (1, 145)), ('query', (2, 144))]
    for s in range(4):
        for lo, hi in ((1, 144), (2, 145), (11, 143), (0, 157),
                       (10, 11), (156, 157), (157, 157), (1, 3), (1, 144)):
            ops.append(('query', (lo, hi, s)))
        for index in (1, 2, 3):
            for count in (0, 1, 2, 3, 31, 32, 33, 1 << 62, LIMIT):
                ops.append(('repeat', (index, count, s)))
    for edits in ((), ((1, 0),), ((1, 1), (3, 0), (1, 11)),
                  ((2, 22), (156, 0), (10, 0)), ((3, 5), (2, 1), (1, 0))):
        ops.append(('replace', (edits,)))
        ops.extend([('repeat', (i, LIMIT, 3)) for i in (1, 2, 3)])
        ops.extend([('query', (1, 144, 2)), ('query', (0, 157)),
                    ('clear', ()), ('query', (0, 157)), ('repeat', (3, 33, 2))])
    return data, 11, 4, ops


def adversarial():
    data = [2 + (11 * i + i // 8) % 26 for i in range(8192)]
    ops = [('query', (1, 68)), ('query', (2, 69))]
    # Grow pivot lists at nine scales, then displace exact and repeat entries.
    for power in range(5, 14):
        span = 1 << power
        for start in range(0, len(data), span):
            ops.append(('query', (start, start + span)))
    for i in range(530):
        ops.append(('query', (i, i + 1 + i % 23)))
    for i in range(134):
        ops.append(('repeat', (i, LIMIT)))
    ops.extend([('query', (0, 8192)), ('query', (2, 69)), ('repeat', (0, LIMIT)),
                ('replace', (((0, 5),),)), ('repeat', (0, LIMIT)), ('clear', ())])

    # A 139-item viewport split into eight unequal leaves. Revisit after
    # single edits on either side of each cut to expose stale ancestors.
    lo, hi = 13, 152
    window = ('query', (lo, hi))
    ops.extend([window, ('replace', (((lo - 1, 6),),)), window])
    for j in range(1, 8):
        cut = lo + (j * (hi - lo) + 7) // 8
        for p in (cut - 1, cut):
            old = data[p]
            new = 2 + (old - 1) % 26
            ops.extend([('replace', (((p, old), (p, new)),)), window,
                        ('query', (lo - 1, hi + 2)), ('query', (p - 1, p + 2))])
        ops.extend([('replace', (((cut + 1, 8), (cut + 1, 9)),)),
                    ('replace', (((cut, 7),),)), window, ('query', (lo + 1, hi - 1))])
    ops.extend([('replace', (((hi - 1, 5), (hi, 6), (lo, 7)),)), window,
                ('replace', (tuple((i, 9) for i in range(40, 46)),)), window,
                ('clear', ()), window, ('query', (lo - 1, hi + 1))])
    return data, 8, 1, ops


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def verify(actual, expected):
    if expected is None:
        if actual is not None:
            raise AssertionError(f"mutator returned {actual!r}")
        return
    if type(actual) is not tuple or len(actual) != 2:
        raise AssertionError(f"invalid reply {actual!r}")
    decoded = actual[0], None if actual[1] is None else fields(actual[1])
    if not exact(decoded, expected):
        raise AssertionError(f"expected {expected!r}, received {decoded!r}")


def run(case, original, candidate):
    codes, width, states, ops = case()
    keys = tuple(Key((i,)) for i in range(28))
    items = tuple(keys[i] for i in codes)
    args = items, scan, join, None
    engines = (('original', original(*args, width=width, states=states)),
               ('candidate', candidate(original, *args, width=width, states=states)))
    saved = []
    counts = Counter()
    for step, (op, raw) in enumerate(ops, 1):
        counts[op] += 1
        args, expected = raw, None
        if op == 'query':
            expected = direct(codes, *raw)
        elif op == 'repeat':
            expected = repeated(codes, *raw)
        elif op == 'replace':
            args = (tuple((i, keys[c]) for i, c in raw[0]),)
            for i, c in raw[0]:
                codes[i] = c
        elif op != 'clear':
            raise ValueError(op)
        for name, engine in engines:
            where = case.__name__, name, step, op, raw
            try:
                answer = getattr(engine, op)(*args)
                verify(answer, expected)
            except Exception as exc:
                raise AssertionError(f"{where!r} failed with {exc}") from exc
            if expected is not None:
                saved.append((where, answer, expected))
    del engines, engine
    for where, answer, expected in saved:
        try:
            verify(answer, expected)
        except Exception as exc:
            raise AssertionError(f"saved answer {where!r} failed with {exc}") from exc
    print(case.__name__, len(ops), "operations per engine", dict(counts),
          len(saved), "saved replies checked across both engines")


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit.py interval.py candidate.py")
    original = load('interval_reference', sys.argv[1]).Interval
    candidate = load('interval_candidate', sys.argv[2]).make
    for case in (ordinary, adversarial):
        run(case, original, candidate)
    print("PASS for two deterministic streams of valid calls only")
