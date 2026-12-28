"""Deterministic differential checks, including large counts and eviction."""

from random import Random

from engine import make


MAX = (1 << 63) - 1
LIMIT = 10**9


def reference(spec, request):
    """Follow each orbit to the first repeat, then skip complete cycles."""
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        seen = {}
        path = []
        prefix = [0]
        while len(path) < count and state not in seen:
            seen[state] = len(path)
            path.append(state)
            prefix.append(prefix[-1] + costs[state][symbol])
            state = nexts[state][symbol]
        if len(path) == count:
            total += prefix[-1]
        else:
            first = seen[state]
            cycles, tail = divmod(count - first, len(path) - first)
            total += cycles * (prefix[-1] - prefix[first]) + prefix[first + tail]
            state = path[first + tail]
    return state, total


def verify(spec, requests):
    first = make(spec)
    nexts, costs = spec
    other = (nexts, tuple(tuple(-v for v in row) for row in costs))
    second = make(other)
    saved = []
    for request in requests:
        expected = reference(spec, request)
        for engine, answer in ((first, expected), (second, (expected[0], -expected[1]))):
            reply = engine.apply(request)
            assert type(reply) is tuple and all(type(v) is int for v in reply)
            assert reply == answer, (request, reply, answer)
            saved.append((reply, answer))
    del engine, first, second
    assert all(reply == answer for reply, answer in saved)


def boundaries():
    toggle = (((1, 0), (0, 0)), ((3, -1), (-2, 4)))
    example = (0, ((0, 5), (1, 2)))
    assert make(toggle).apply(example) == (0, 8)
    verify(toggle, [example, (0, tuple(reversed(example[1]))), (1, ())])
    verify((((0,),), ((-LIMIT,),)), [(0, ((0, MAX),) * 4), (0, ((0, 0),))])

    # A tail entering a signed three-cycle, with a second symbol that resets it.
    spec = (((1, 0), (2, 0), (3, 0), (1, 0)),
            ((-7, 3), (LIMIT, -1), (-LIMIT, 2), (-5, 11)))
    requests = [(3, ()), (1, ((1, 0), (0, 0)))]
    for k in range(63):
        n = 1 << k
        requests.append((k % 4, ((0, n - 1), (1, 0), (0, n), (1, 1), (0, n + 1))))
    requests.append((3, ((0, MAX), (1, MAX), (0, MAX))))
    verify(spec, requests)


def random_cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    for states, symbols in ((2, 1), (7, 5), (37, 13), (3, 256)):
        nexts = tuple(tuple(pick(states) for _ in range(symbols)) for _ in range(states))
        costs = tuple(tuple(pick(2 * LIMIT + 1) - LIMIT for _ in range(symbols))
                      for _ in range(states))
        requests = [(0, tuple((b, 2 + b) for b in range(symbols)))]
        for _ in range(64):
            runs = []
            for _ in range(pick(33)):
                count = (pick(4), pick(1000), 1 << pick(63), MAX - pick(1000))[pick(4)]
                runs.append((pick(symbols), count))
            requests.append((pick(states), tuple(runs)))
        verify((nexts, costs), requests)


def eviction():
    # 128 levels fit. Fill them with 2 + 63 + 63, then grow the oldest table.
    n = 4096
    spec = (tuple(((s + 1) % n, (s * 3) % n, s // 2) for s in range(n)),
            tuple((s - 10, LIMIT - s, s - LIMIT) for s in range(n)))
    engine = make(spec)
    initial = (n - 1, ((0, 3), (1, MAX), (2, MAX)))
    saved = engine.apply(initial)
    expected = reference(spec, initial)
    assert saved == expected
    for request in ((7, ((0, MAX), (1, MAX), (2, MAX))), initial):
        assert engine.apply(request) == reference(spec, request)
    del engine
    assert saved == expected


def main():
    boundaries()
    for seed in (1, 2):
        random_cases(seed)
    eviction()
    print("ok")


if __name__ == "__main__":
    main()
