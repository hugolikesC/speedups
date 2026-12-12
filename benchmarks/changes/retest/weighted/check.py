"""Compare protected plans with exhaustive legal eviction decisions."""

from argparse import ArgumentParser
from itertools import permutations, product
from random import Random

from penalties import Plan, _select, solve


def _touch(state, key):
    return tuple(x for x in state if x != key)+(key,)


def baseline(req, weights, k, warm, *, farthest=False):
    state = tuple(warm)
    misses = []
    for t, x in enumerate(req):
        if x not in state:
            misses.append(t)
            if len(state) == k:
                if farthest:
                    future = req[t+1:]
                    # max chooses the oldest resident among tied last uses.
                    victim = max(state, key=lambda y: future.index(y) if y in future else len(req))
                else:
                    victim = state[0]
                state = tuple(y for y in state if y != victim)
        state = _touch(state, x)
    return sum(weights[t] for t in misses), tuple(misses), state


def _exhaustive(req, weights, k, warm, allowed):
    """All reachable states, keeping the best (cost, misses) per identical state."""
    states = {tuple(warm): (0, 0)}
    for t, key in enumerate(req):
        after = {}
        for state, score in states.items():
            if key in state:
                choices = [_touch(state, key)]
            elif t not in allowed:
                continue
            else:
                score = score[0]+weights[t], score[1]+1
                if len(state) < k:
                    choices = [state+(key,)]
                else:
                    choices = [state[:i]+state[i+1:]+(key,) for i in range(k)]
            for cache in choices:
                if cache not in after or score < after[cache]:
                    after[cache] = score
        states = after
    return states


def _replay(req, weights, k, warm, plan):
    state = tuple(warm)
    misses, actions = [], []
    victims = dict(plan.evictions)
    for t, key in enumerate(req):
        if key not in state:
            misses.append(t)
            if len(state) == k:
                out = victims[t]
                assert out in state
                actions.append((t, out))
                state = tuple(x for x in state if x != out)
        state = _touch(state, key)
        assert len(state) <= k
    assert tuple(actions) == plan.evictions
    assert tuple(misses) == plan.misses
    assert sum(weights[t] for t in misses) == plan.cost
    assert state == plan.final


def check(req, weights, k, warm=()):
    plan = solve(iter(req), iter(weights), k, iter(warm))
    _replay(req, weights, k, warm, plan)
    lru_cost, lru_misses, final = baseline(req, weights, k, warm)
    assert set(plan.misses) <= set(lru_misses)
    assert plan.cost <= lru_cost and plan.final == final
    states = _exhaustive(req, weights, k, warm, set(lru_misses))
    score = plan.cost, len(plan.misses)
    assert score == states[final] == min(states.values()), (req, weights, k, warm, plan, states)
    return plan


def examples():
    req = "CAAB"
    weights = [1, 1, 1, 10]
    plan = check(req, weights, 2, "AB")
    assert plan == Plan(2, (0, 1), ((0, "A"), (1, "C")), ("A", "B"))
    assert baseline(req, weights, 2, "AB", farthest=True) == (11, (0, 3), plan.final)
    assert baseline(req, weights, 2, "AB") == (12, (0, 1, 3), plan.final)
    req, weights = "ABCDBEFGEA", [1]*9+[100]
    plan = check(req, weights, 2)
    cost, misses, final = baseline(req, weights, 2, (), farthest=True)
    assert (cost, len(misses), final) == (107, 8, plan.final)
    assert (plan.cost, len(plan.misses)) == (9, 9)
    # The LRU-hit requirement can cost something even at the same final state.
    req, weights = "CBA", [1, 1, 100]
    protected = check(req, weights, 2, "AB")
    free = _exhaustive(req, weights, 2, "AB", set(range(3)))
    assert protected.cost == 101 and free[protected.final] == (2, 2)

    assert check((), (), 2, [None, 1]).final == (None, 1)
    check([None, 4, (1,), None, 4], [1, 0, 0, 0, 2**4096], 2, [4, None])
    check(["x"]*20, [0]*20, 1)
    check("CAA", [0]*3, 20, "AB")
    check("ABCDDEED", [0]*8, 2, "AD")
    assert solve("BAAB", [1]*4, 1).misses == (0, 1, 3)
    for args in [
        ("XY", [1], 2), ("X", [1, 2], 2), ("X", [True], 2),
        ("X", [-1], 2), ("X", [1.1], 2), ("", [], 0), ("", [], True),
        ("", [], -1), ("", [], 1, "XY"), ("", [], 2, "XX"), ([[]], [1], 1),
    ]:
        try:
            solve(*args)
        except (TypeError, ValueError):
            continue
        raise AssertionError(args)


def flows(rng, count):
    # One best lane uses both outer intervals. Reaching the two-lane
    # optimum requires rerouting it through residual reverse arcs.
    chain = [(0, 2, 3), (1, 4, 2), (3, 6, 2), (5, 7, 3), (0, 7, 1)]
    assert _select(7, 2, chain) == [True]*4+[False]
    for _ in range(count):
        n, lanes = rng.randint(1, 9), rng.randrange(4)
        jobs = []
        for _ in range(rng.randrange(10)):
            a, b = sorted(rng.sample(range(n+1), 2))
            jobs.append((a, b, rng.randint(1, 10)))
        def value(bits):
            load = [0]*n
            saved = 0
            for take, (a, b, w) in zip(bits, jobs):
                if take:
                    saved += w
                    for i in range(a, b):
                        load[i] += 1
                        if load[i] > lanes:
                            return -1
            return saved
        got = value(_select(n, lanes, jobs))
        assert got == max(map(value, product((0, 1), repeat=len(jobs))))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    quick = parser.parse_args().quick
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    examples()
    rng = Random(73039)
    flows(rng, 40 if quick else 500)
    alphabet = range(3)
    symbols = list(product(alphabet, (0, 3)))
    count = 0
    for k in (1, 2, 3):
        for q in range(k+1):
            for warm in permutations(alphabet, q):
                for n in range(3 if quick else 5):
                    for trace in product(symbols, repeat=n):
                        req = tuple(x for x, _ in trace)
                        costs = tuple(w for _, w in trace)
                        check(req, costs, k, warm)
                        count += 1
                for n in ([3] if quick else [5, 6]):
                    for req in product(alphabet, repeat=n):
                        costs = [1]*n
                        result = check(req, costs, k, warm)
                        cost, misses, final = baseline(req, costs, k, warm, farthest=True)
                        assert result.cost == cost and final == result.final
                        count += 1
    print("Exhaustive warm-state, request and penalty cases", count)
    random_count = 80 if quick else 1000
    for _ in range(random_count):
        k, n = rng.randrange(1, 6), rng.randrange(1, 22)
        warm = rng.sample(range(8), rng.randrange(k+1))
        req = [rng.randrange(8) for _ in range(n)]
        weights = [rng.choice([0, 1, 2, 5, 100, 2**127]) for _ in range(n)]
        check(req, weights, k, warm)
    print("Random weighted cases against exhaustive eviction", random_count)


if __name__ == "__main__":
    main()
