"""Pass the reference interval.py path as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def forbidden(self, *args):
        raise AssertionError("unexpected access")

    __eq__ = __ne__ = __lt__ = __gt__ = __setattr__ = __repr__ = forbidden


def check_stream(base, n, width, states, seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        log = []
        for pos, item in enumerate(piece, offset):
            log.append((pos, state, item.data))
            state = (state * item.data + pos + 1) % states
        return state, Box(tuple(log))

    def join(left, right):
        return Box(left.data + right.data)

    items = tuple(Box(pick(5)) for _ in range(n))
    identity = Box(())
    args = items, scan, join, identity
    engines = [base(*args, width=width, states=states),
               make(base, *args, width=width, states=states)]
    rows = list(items)
    saved = []

    def request(name, a, b, state):
        expected = []
        end = state
        positions = range(a, b) if name == "query" else [a] * b
        for pos in positions:
            code = rows[pos].data
            expected.append((pos, end, code))
            end = (end * code + pos + 1) % states
        for engine in engines:
            reply = getattr(engine, name)(a, b, state)
            assert type(reply) is tuple and len(reply) == 2
            assert type(reply[0]) is int and type(reply[1]) is Box
            assert reply[0] == end and reply[1].data == tuple(expected)
            if not expected:
                assert reply[1] is identity
            saved.append((reply, end, tuple(expected)))

    def change(edits):
        for engine in engines:
            assert engine.replace(edits) is None
        for pos, value in edits:
            rows[pos] = value

    request("query", 0, n, 0)
    change(())
    if n:
        # Repeated holes, duplicate edits, changing input to the right gap.
        for turn in range(9):
            positions = (n // 3, n // 3, n - 1) if turn < 5 else (turn % n,)
            change(tuple((p, Box(pick(5))) for p in positions))
            request("query", 0, n, turn % states)
            request("query", n // 4, n, 0)
            request("repeat", positions[0], turn * 3, 0)
        change(((0, rows[0]),))
        for i in range(n):
            request("repeat", i, 5, 0)
        request("repeat", 0, 5, 0)

    for _ in range(120):
        action = pick(10)
        if not n or action == 0:
            for engine in engines:
                assert engine.clear() is None
        elif action <= 3:
            change(tuple((pick(n), Box(pick(6))) for _ in range(pick(7))))
        elif action <= 5:
            request("repeat", pick(n), pick(24), pick(states))
        elif action == 6:
            request("query", 0, n, pick(states))
        else:
            lo = pick(n + 1)
            request("query", lo, lo + pick(n - lo + 1), pick(states))
    for lo in range(n + 1):
        for hi in range(lo, min(n, lo + 12) + 1):
            request("query", lo, hi, pick(states))
    return saved


def long_repeats(base):
    # A finite noncommutative output gives an independent short-cycle oracle.
    identity = (0, 1, 2)
    permutations = ((2, 1, 0), (1, 2, 0), (1, 0, 2))

    def join(a, b):
        return b[a[0]], b[a[1]], b[a[2]]

    def scan(piece, offset, state):
        total = identity
        for pos, value in enumerate(piece, offset):
            total = join(total, permutations[(state + pos) % 3])
            state = (state + pos + value) % 7
        return state, total

    engine = make(base, (5, 7), scan, join, identity, width=1, states=7)
    for value in (7, 4, 2):
        engine.replace(((1, 3), (1, value)))
        for state in range(7):
            path = []
            pair = (state, identity)
            while pair not in path:
                path.append(pair)
                q, item = scan((value,), 1, pair[0])
                pair = q, join(pair[1], item)
            start = path.index(pair)
            for n in (0, 1, 2, 9, 128, (1 << 62) + 19, (1 << 63) - 1):
                i = n if n < len(path) else start + (n - start) % (len(path) - start)
                assert engine.repeat(1, n, state) == path[i]
        engine.clear()


def work(base, original, schedule):
    counts = [0, 0, 0]

    def scan(piece, offset, state):
        counts[0] += len(piece)
        counts[1] += 1
        return state, sum(piece)

    def join(left, right):
        counts[2] += 1
        return left + right

    rows = list(range(4096))
    args = tuple(rows), scan, join, 0
    engine = base(*args, width=64) if original else make(base, *args, width=64)
    assert engine.query(0, len(rows)) == (0, sum(rows))
    cold = tuple(counts)
    for turn, positions in enumerate(schedule):
        patch = tuple((i, turn - i) for i in positions)
        engine.replace(patch)
        for i, value in patch:
            rows[i] = value
        result = engine.query(0, len(rows))
        assert result == (0, sum(rows))
        before = tuple(counts)
        assert engine.query(0, len(rows)) == result
        assert before == tuple(counts)
    return cold, tuple(counts)


def main():
    spec = spec_from_file_location("reference_interval", argv[1])
    reference = module_from_spec(spec)
    spec.loader.exec_module(reference)
    base = reference.Interval
    for seed in (1, 2):
        for n, width in ((0, 2), (1, 1), (7, 12), (11, 1), (23, 4), (57, 7)):
            for states in (1, 5):
                retained = check_stream(base, n, width, states, seed)
                for reply, end, log in retained:
                    assert reply[0] == end and reply[1].data == log
    long_repeats(base)
    silent = make(base, (None, False, True), lambda p, i, s: (s, None),
                  lambda a, b: None, None, width=1)
    assert silent.query(0, 3) == silent.repeat(2, 111) == (0, None)
    print("Cold and total counts in order of scanned items, scans, joins")
    for name, schedule in (("fixed", [(2049,)] * 16),
                           ("separated", [(257, 1570, 3321)] * 16),
                           ("moving", [(200 + (i // 2) * 200,) for i in range(16)]),
                           ("dense", [tuple(range(1, 4096, 64))] * 4)):
        print(name, "reference", work(base, True, schedule),
              "candidate", work(base, False, schedule))


if __name__ == "__main__":
    main()
