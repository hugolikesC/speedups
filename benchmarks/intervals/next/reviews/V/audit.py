"""Run with python3 -B audit.py PATH/TO/interval.py PATH/TO/candidate.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Token(tuple):
    """An immutable value whose interpretation belongs to the callbacks."""
    __slots__ = ()
    __hash__ = None

    def __new__(cls, payload):
        return tuple.__new__(cls, (payload,))

    @property
    def payload(self):
        return tuple.__getitem__(self, 0)

    def forbidden(self, *args):
        raise AssertionError("opaque token inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __len__ = __getitem__ = __iter__ = __repr__ = forbidden


BLANK = Token(())
ABSENT = Token(None)
LIMIT = (1 << 63) - 1


def proofs(piece, pos, mode):
    # A page, proof strip, dial advance or explicit preset selection.
    assert type(piece) is tuple and piece
    first = []
    for i, item in enumerate(piece, pos):
        op, label = item.payload
        if op in ("page", "strip") and len(first) < 3:
            first.append((i, label, mode, op == "strip"))
        if op in ("strip", "advance"):
            mode = (mode + 1) % 5
        elif op == "select":
            mode = label % 5
    return mode, Token(tuple(first)) if first else BLANK


def combine(left, right):
    a, b = left.payload, right.payload
    if not a:
        return right
    if not b or len(a) == 3:
        return left
    return Token((a + b)[:3])


def proof_oracle(model, method, a, b, mode):
    if method == "repeat":
        op, label = model[a]
        if not b:
            return mode, ()
        if op == "select":
            return label % 5, ()
        rotates = op != "page"
        out = (mode + b * rotates) % 5
        if op == "advance":
            return out, ()
        return out, tuple((a, label, (mode + j * rotates) % 5, rotates)
                          for j in range(min(3, b)))
    # Expand a real interval in full, then take its first three outputs.
    produced = []
    for i in range(a, b):
        op, label = model[i]
        if op == "select":
            mode = label % 5
        elif op == "advance":
            mode = (mode + 1) % 5
        elif op == "page":
            produced.append((i, label, mode, False))
        else:
            produced.append((i, label, mode, True))
            mode = (mode + 1) % 5
    return mode, tuple(produced[:3])


def priority(piece, pos, state):
    assert type(piece) is tuple and piece
    best = piece[0]
    for item in piece[1:]:
        if item.payload[0] > best.payload[0]:
            best = item
    return state, best


def earlier(left, right):
    if left.payload is None:
        return right
    if right.payload is None or left.payload[0] >= right.payload[0]:
        return left
    return right


def priority_oracle(model, method, a, b, state):
    if method == "repeat":
        return state, model[a] if b else None
    return state, max(model[a:b], key=lambda x: x[0], default=None)


def typed(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(typed(i, j) for i, j in zip(x, y))
    return x == y


def verify(reply, expected, trace):
    if expected is None:
        if reply is not None:
            raise AssertionError((trace, "expected None from mutator"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Token:
        raise AssertionError((trace, "expected (state, Token)"))
    observed = (reply[0], reply[1].payload)
    if not typed(observed, expected):
        raise AssertionError((trace, "expected", expected, "observed", observed))


def exercise(base, make, name, values, actions, spec):
    width, states, scan, join, identity, oracle = spec
    args = (tuple(map(Token, values)), scan, join, identity)
    opts = dict(width=width, states=states)
    engines = (base(*args, **opts), make(base, *args, **opts))
    model = list(values)
    counts = dict.fromkeys(("query", "repeat", "replace", "clear"), 0)
    saved = []
    for n, action in enumerate(actions, 1):
        method, *params = action
        counts[method] += 1
        if method == "replace":
            edits, = params
            for i, value in edits:
                model[i] = value
            params = (tuple((i, Token(v)) for i, v in edits),)
            expected = None
        elif method == "clear":
            expected = None
        else:
            expected = oracle(model, method, *params)
        for implementation, engine in zip(("original", "candidate"), engines):
            trace = name, implementation, n, action
            try:
                reply = getattr(engine, method)(*params)
            except Exception as error:
                raise AssertionError((trace, "raised", type(error).__name__)) from error
            verify(reply, expected, trace)
            if expected is not None:
                saved.append((reply, expected, trace))
    del engine, engines
    for reply, expected, trace in saved:
        verify(reply, expected, trace)
    print(name, counts, "saved replies checked", len(saved))
    return sum(counts.values())


def ordinary():
    rng = Random(1)
    def ticket():
        return rng.choice(("page", "page", "strip", "advance", "select")), rng.randrange(100)
    n = 97
    values = tuple(ticket() for _ in range(n))
    actions = [("query", 0, n, 0), ("replace", ()), ("repeat", 0, 0, 2)]
    for step in range(108):
        if step in (34, 78):
            actions.append(("clear",))
        mode = rng.randrange(5)
        if step % 4 == 0:
            p = rng.randrange(n)
            actions.append(("replace", ((p, ticket()), (rng.randrange(n), ticket()),
                                        (p, ticket()))))
            actions.append(("query", 0, n, mode))
        elif step % 4 == 1:
            actions.append(("repeat", rng.randrange(n), rng.randrange(36), mode))
        else:
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            actions.append(("query", lo, hi, mode))
    return values, actions


def silent():
    # Preset changes through empty-output blocks affect later proof strips.
    values = [("advance", i) for i in range(91)]
    for i in (37, 39, 40, 70, 89):
        values[i] = ("strip", i)
    values[51] = ("select", 2)
    actions = [("query", 0, 91, 0), ("replace", ((0, ("select", 4)), (70, ("page", 55)))),
               ("query", 0, 91, 0), ("query", 35, 91, 0), ("query", 32, 72, 3),
               ("query", 0, 91, 1), ("query", 0, 91, 0)]
    # The first three outputs can saturate while the state still rotates.
    for n in (0, 1, 2, 3, 4, 8, 9, 2**32 + 17, LIMIT, LIMIT):
        actions.append(("repeat", 37, n, 3))
    actions.extend(("repeat", 37, n, 3) for n in range(5, 41))
    actions += [("replace", ((37, ("select", 3)), (37, ("page", 82)))),
                ("repeat", 37, LIMIT, 3), ("query", 0, 91, 2)]
    actions.extend(("repeat", i, 17, 0) for i in range(66))
    actions += [("repeat", 37, LIMIT, 3), ("replace", ((39, ("advance", 4)),)),
                ("clear",), ("query", 0, 91, 2), ("query", 91, 91, 4)]
    return values, actions


def cuts():
    # Multiple edits in one four-child group. Earlier prefixes can stop
    # changing by identity while a later edited child changes the winner.
    n = 88
    scores = {2: 80, 5: 50, 11: 70, 19: 60, 85: 33}
    values = tuple((scores.get(i, 0), i) for i in range(n))
    actions = [("query", 0, n, 0)]
    for serial, (x, y) in enumerate(((65, 95), (55, 91), (20, 10), (12, 9),
                                      (84, 84), (6, 7)), 1):
        edits = ((16, (y, -serial)), (8, (x, serial)), (87, (x, serial + 500)))
        actions += [("replace", edits), ("query", 7, 12, 0), ("query", 0, n, 0),
                    ("query", 5, 33, 0), ("query", 60, n, 0)]
    actions += [("replace", ((5, (4, 5)), (19, (2, 19)))),
                ("replace", ((8, (97, 1)), (8, (5, 2)), (16, (2, 4)))),
                ("query", 0, n, 0), ("query", 5, 30, 0),
                ("repeat", 8, LIMIT, 0), ("replace", ((8, (100, 80)),)),
                ("repeat", 8, LIMIT, 0), ("query", 0, n, 0)]
    # Dense invalidation followed by nonaligned queries, including a clipped end.
    actions.append(("replace", tuple((i, (i % 23, -i)) for i in range(0, n, 10))))
    actions.extend(("query", lo, hi, 0) for lo in range(18) for hi in range(72, n + 1))
    actions += [("query", 0, 72, 0), ("clear",), ("query", 0, n, 0)]
    return values, actions


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load("interval_reference", base_path).Interval
    make = load("interval_subject", candidate_path).make
    modes = (9, 5, proofs, combine, BLANK, proof_oracle)
    ranks = (11, 1, priority, earlier, ABSENT, priority_oracle)
    total = exercise(base, make, "print queue", *ordinary(), modes)
    total += exercise(base, make, "silent blocks", *silent(), modes)
    total += exercise(base, make, "priority edits", *cuts(), ranks)
    print("PASS", total, "operations per implementation")


if __name__ == "__main__":
    main(*sys.argv[1:])
