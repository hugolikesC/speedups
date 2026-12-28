"""Differential audit for two trusted interval modules passed on the CLI."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque(tuple):
    """Immutable payload. Only the callbacks and the verifier open it."""
    __slots__ = ()
    __hash__ = None

    @property
    def value(self):
        return tuple.__getitem__(self, 0)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque object")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __len__ = __getitem__ = __iter__ = __repr__ = forbidden


class Scanner:
    __hash__ = None

    def __call__(self, piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError("invalid scan piece")
        quoted, escaped = bool(state & 1), bool(state & 2)
        marks = []
        for index, item in enumerate(piece, offset):
            char = item.value
            if escaped:
                escaped = False
            elif char == 92:
                escaped = True
            elif char == 34:
                quoted = not quoted
            elif not quoted and char in (44, 10):
                marks.append((index, char == 10))
        value = Opaque((tuple(marks),)) if marks else None
        return int(quoted) + 2 * escaped, value


class Join:
    __hash__ = None

    def __call__(self, left, right):
        if left is None:
            return right
        if right is None:
            return left
        return Opaque((left.value + right.value,))


def oracle(data, positions, state):
    # A separate four-state transition table over the raw editor buffer.
    marks = []
    for index in positions:
        char = data[index]
        if char == 34:
            state = (1, 0, 0, 1)[state]
        elif char == 92:
            state = (2, 3, 0, 1)[state]
        else:
            if state == 0:
                if char == 10:
                    marks.append((index, True))
                elif char == 44:
                    marks.append((index, False))
            state = (0, 1, 0, 1)[state]
    return state, tuple(marks) if marks else None


def unpack(pair):
    if type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not int:
        raise AssertionError("expected a pair with a plain integer state")
    state, obj = pair
    if obj is None:
        return state, None
    if type(obj) is not Opaque or type(obj.value) is not tuple:
        raise AssertionError("changed contribution type")
    for m in obj.value:
        if (type(m) is not tuple or len(m) != 2 or
                type(m[0]) is not int or type(m[1]) is not bool):
            raise AssertionError("changed delimiter type")
    return state, obj.value


def ordinary():
    line = b'%03d,"matte,blue",A\\,B,12\n'
    data = b"".join(line % i for i in range(30))
    stride = len(line % 0)
    quote = (line % 0).index(b'"')
    ops = [("query", 0, len(data)), ("replace", ()), ("repeat", 0, 0, 3)]
    for i in range(12):
        lo = i * stride
        pos = lo + quote
        ops.extend((("query", lo, lo + 10 * stride),
                    ("query", pos, pos + 17, i % 4),
                    ("repeat", pos - 1, 2 + i, i % 4),
                    ("replace", ((pos, 92), (pos, 32 if i % 2 else 34))),
                    ("query", lo, lo + 10 * stride),
                    ("repeat", pos, 9, i % 4),
                    ("query", lo, lo, 3)))
        if i == 6:
            ops.append(("clear",))
    ops.append(("query", 0, len(data)))
    return data, 16, ops


def adversarial():
    g = 37
    n = 33 * g + 5
    data = (b"a,b,c,d\n" * (n // 8 + 1))[:n]
    span = 8 * g
    # The first two requests admit coarse tiles. Two writes before the
    # next read displace the most recent edit marker onto the clipped tail.
    ops = [("query", 0, n - 1), ("query", 0, n),
           ("replace", ((2 * g + 6, 34),)),
           ("replace", ((n - 1, 34),)),
           ("query", 0, n), ("query", 0, n - 1),
           ("replace", ((span, 44), (span, 34), (span - 1, 92))),
           ("query", 0, n)]
    for state in (0, 1, 3, 2, 0):
        for scale in (4, 8, 16, 32):
            for delta in (-1, 0, 1):
                ops.append(("query", n - scale * g - delta, n, state))
        ops.append(("query", 3, n - 1, state))
    # Exactly half the base blocks are dirty.
    ops.extend((("replace", tuple((g * j, 44) for j in range(17))),
                ("query", 0, n), ("query", 1, n), ("clear",)))
    # Fill and invalidate the small-range cache during reduced sampling.
    ops.extend(("query", i, i + 3) for i in range(65))
    ops.append(("replace", ((64, 10),)))
    ops.extend([("query", 64, 67)] * 35)
    # Evict power rows and overflow the exact range/repetition cache.
    ops.extend(("repeat", i, 1 + i % 17, i % 4) for i in range(131))
    ops.extend((("repeat", 0, 1, 0), ("query", 0, n)))
    for char in (34, 92):
        ops.append(("replace", ((0, 44), (0, char))))
        for count in ((1 << 63) - 1, (1 << 62), (1 << 63) - 1):
            for state in range(4):
                ops.append(("repeat", 0, count, state))
        ops.append(("query", 0, n))
    ops.extend((("clear",), ("query", 0, n), ("query", n, n, 1)))
    return data, g, ops


def replay(name, case, base, make):
    raw, width, ops = case
    data = bytearray(raw)
    args = (tuple(Opaque((b,)) for b in raw), Scanner(), Join(), None)
    opts = dict(width=width, states=4)
    engines = (base(*args, **opts), make(base, *args, **opts))
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for step, (op, *args) in enumerate(ops, 1):
        counts[op] += 1
        state = args[2] if len(args) == 3 else 0
        if op == "query":
            expected = oracle(data, range(args[0], args[1]), state)
        elif op == "repeat":
            pos, count = args[:2]
            if count > 128:
                # Neither symbol emits marks. After the first visit both
                # transition maps have period two, including escaped starts.
                if data[pos] not in (34, 92):
                    raise AssertionError("unbounded oracle request")
                count = 2 + count % 2
            expected = oracle(data, (pos,) * count, state)
        else:
            expected = None
            if op == "replace":
                edits = args[0]
                for pos, char in edits:
                    data[pos] = char
                args = (tuple((pos, Opaque((char,))) for pos, char in edits),)
        for role, engine in zip(("base", "candidate"), engines):
            result = getattr(engine, op)(*args)
            context = name, step, role, ops[step - 1]
            if expected is None:
                if result is not None:
                    raise AssertionError((context, "mutator returned a value"))
            else:
                actual = unpack(result)
                if actual != expected:
                    raise AssertionError((context, expected, actual))
                saved.append((context, result, expected))
    print(name, "operations per engine", len(ops), counts)
    return saved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load("reference_interval", base_path).Interval
    make = load("checked_candidate", candidate_path).make
    replies = replay("ordinary", ordinary(), base, make)
    replies.extend(replay("adversarial", adversarial(), base, make))
    for context, result, expected in replies:
        if unpack(result) != expected:
            raise AssertionError((context, "retained answer changed"))
    print("PASS", len(replies), "retained replies across both engines")


if __name__ == "__main__":
    main(*sys.argv[1:])
