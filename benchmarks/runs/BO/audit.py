"""Deterministic differential tests for weighted finite-state run engines."""

from itertools import product
from random import Random


_MAX = (1 << 63) - 1
_COST = 10**9


def _oracle(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        if not count:
            continue
        # Index i names the state and accumulated cost BEFORE step i.
        first = {}
        path = []
        prefix = [0]
        while len(path) < count and state not in first:
            first[state] = len(path)
            path.append(state)
            prefix.append(prefix[-1] + costs[state][symbol])
            state = nexts[state][symbol]
        if len(path) == count:
            total += prefix[-1]
        else:
            entry = first[state]
            turns, rest = divmod(count - entry, len(path) - entry)
            total += prefix[entry + rest] + turns * (prefix[-1] - prefix[entry])
            state = path[entry + rest]
    return state, total


def _powers():
    yield 0, ()
    yield 0, ((0, 0),) * 4
    for bit in range(63):
        for offset in (-1, 0, 1):
            yield 0, ((0, (1 << bit) + offset),)
    yield 0, ((0, _MAX - 1),)
    yield 0, ((0, _MAX),)
    yield 0, ((0, _MAX), (0, 0), (0, _MAX), (0, _MAX))
    yield 0, ((0, _MAX),) * 129


def _tiny():
    for start in range(2):
        yield start, ()
        for count in (*range(7), _MAX - 1, _MAX):
            yield start, ((0, count),)
        yield start, ((0, 1), (0, 0), (0, 2), (0, 3))


def _words():
    for start in range(2):
        for size in range(4):
            for word in product((0, 1), repeat=size):
                yield start, tuple((symbol, 1) for symbol in word)
        yield start, ((1, 2), (0, 0), (1, _MAX), (0, 3))


def _wide():
    for symbol in range(256):
        yield symbol % 3, ((symbol, 1), (255, 0), (symbol, _MAX - symbol))
    yield 2, tuple((b, 1 + b % 7) for b in range(255, -1, -1))
    yield 1, ((255, _MAX), (0, 1), (255, _MAX))


def _long():
    # From state 0 the first 2049 steps enter a cycle of length 2047.
    for start in (0, 2048, 2049, 4095):
        tail = max(0, 2049 - start)
        for center in (tail, tail + 2047, tail + 4094, 1 << 62, _MAX - 1):
            for count in range(max(0, center - 1), center + 2):
                yield start, ((0, count),)
        yield start, ((0, 2049), (0, 2047), (0, _MAX))


def _random_requests(draw, n, m):
    for i in range(64):
        start = draw(n)
        size = (0, 1, 2, 64, 65, 129)[i] if i < 6 else draw(25)
        runs = []
        for _ in range(size):
            symbol = runs[-1][0] if runs and draw(4) == 0 else draw(m)
            kind = draw(8)
            if kind < 3:
                count = kind
            elif kind == 3:
                count = draw(2 * n + 1)
            elif kind == 4:
                count = (1 << draw(63)) + draw(3) - 1
            elif kind == 5:
                count = _MAX - draw(8)
            elif kind == 6:
                count = draw(10**6)
            else:
                count = (draw(1 << 31) << 32) + draw(1 << 32)
            runs.append((symbol, count))
        yield start, tuple(runs)


def _random_batches(seed):
    rng = Random(seed)

    def draw(bound):
        return int(rng.random() * bound)

    def matrix(n, m, value):
        return tuple(tuple(value() for _ in range(m)) for _ in range(n))

    def weight():
        if draw(2):
            return (-_COST, -1, 0, 1, _COST)[draw(5)]
        return draw(2 * _COST + 1) - _COST

    for n, m in ((1, 7), (2, 5), (3, 3), (5, 1), (7, 4), (13, 6),
                 (16, 16), (31, 8), (64, 9), (96, 16), (113, 5)):
        a, b = (matrix(n, m, lambda: draw(n)) for _ in range(2))
        c, d = (matrix(n, m, weight) for _ in range(2))
        # Share just the costs or just the transitions, then reuse the same spec.
        spec = (a, c)
        yield f"seed {seed} {n}x{m}", (spec, (a, d), (b, c), spec), _random_requests(draw, n, m)


def _batches():
    single = tuple((((0,),), ((cost,),)) for cost in (_COST, -_COST, 0))
    yield "self loops", single, _powers()
    cancel = (((0, 0, 0),), ((_COST, -_COST, 1),))
    yield "cancellation", (cancel,), (
        (0, ((0, _MAX), (2, 1), (1, _MAX))),
        (0, ((1, _MAX), (0, _MAX - 1), (2, _COST))),
    )

    # A tail into a negative cycle, a separate zero-sum cycle and a reset.
    fork = (((1, 0), (2, 0), (3, 0), (4, 0), (2, 5), (6, 0), (5, 0)),
            ((3, 0), (-7, 1), (_COST, 2), (-_COST, 3), (-1, 4), (_COST, 5), (-_COST, 6)))
    yield "mixed shapes", (fork, cancel, single[0]), _powers()
    yield "disconnected", (fork,), (
        (s, ((0, _MAX), (1, 1), (0, 5), (1, 2))) for s in range(7)
    )

    for x, y in product(range(2), repeat=2):
        for low in (-1, 0, 1):
            specs = tuple((((x,), (y,)), ((low,), (high,))) for high in (-1, 0, 1))
            yield f"unary {x}{y} {low}", specs, _tiny()
    for row0, row1 in product(product(range(2), repeat=2), repeat=2):
        spec = ((row0, row1), ((-7, 0), (13, 7)))
        yield f"binary {row0} {row1}", (spec,), _words()

    wide = (tuple(tuple((s * (1 + b % 2) + b) % 3 for b in range(256)) for s in range(3)),
            tuple(tuple(256 * s + b - 384 for b in range(256)) for s in range(3)))
    yield "256 symbols", (wide,), _wide()
    long = (tuple((s + 1,) for s in range(4095)) + ((2049,),),
            tuple((_COST - s if s % 2 else s - _COST,) for s in range(4096)))
    yield "4096 states", (long,), _long()
    for seed in (1, 2):
        yield from _random_batches(seed)


def _check(reply, expected, case, phase):
    if (type(reply) is not tuple or len(reply) != 2
            or type(reply[0]) is not int or type(reply[1]) is not int):
        raise AssertionError(f"{case} {phase} expected a plain tuple of two plain ints")
    if reply != expected:
        raise AssertionError(f"{case} {phase} expected {expected}, got {reply}")


def exercise(make) -> dict[str, int]:
    """Raise on the first mismatch or return deterministic coverage counts."""
    stats = dict(engines=0, requests=0, runs=0, saved_checks=0)
    for name, specs, requests in _batches():
        engines = []
        saved = []

        def probe(slot, request, step):
            case = f"{name}, engine {slot}, request {step}"
            expected = _oracle(specs[slot], request)
            reply = engines[slot].apply(request)
            _check(reply, expected, case, "immediate")
            stats["requests"] += 1
            stats["runs"] += len(request[1])
            return reply, expected, case

        anchors = []
        for slot, spec in enumerate(specs):
            engines.append(make(spec))
            stats["engines"] += 1
            rows = spec[0]
            anchors.append((len(rows) - 1, ((len(rows[0]) - 1, 2), (0, 1))))
            saved.append(probe(slot, anchors[slot], "initial"))
        for step, request in enumerate(requests):
            for slot in range(len(engines)):
                record = probe(slot, request, step)
                if step in (0, 3, 7, 15, 31, 63):
                    saved.append(record)
            if len(engines) > 1 and step % 8 == 3:
                # Give even identical engines different request histories.
                slot = (step // 8) % len(engines)
                start = step % len(specs[slot][0])
                probe(slot, (start, ((0, step + 1),)), f"{step} extra")

        # Keep the original objects through later calls and every teardown.
        while True:
            for slot in range(len(engines)):
                probe(slot, anchors[slot], f"replay with {len(engines)} live")
            for reply, expected, case in saved:
                _check(reply, expected, case, f"saved with {len(engines)} live")
                stats["saved_checks"] += 1
            if not engines:
                break
            engines.pop()
    return stats
