"""Six deterministic development profiles of finite-state event runs."""

from math import gcd
from random import Random


def _requests(rng, states, rounds, commands):
    # Exercise both empty forms while preserving the event order.
    result = []
    first = rng.randrange(states)
    for t in range(rounds):
        start = (first + t) % states if t < 2 else rng.randrange(states)
        runs = commands(t)
        if t == 3:
            runs = ((runs[0][0], 0),) + runs[1:]
        elif t == rounds // 2:
            runs = ()
        result.append((start, runs))
    return result


def _turns(rng):
    states, symbols = 96, 16
    offsets = rng.sample([k for k in range(1, states) if gcd(k, states) == 1], symbols)
    nexts = tuple(tuple((q + k) % states for k in offsets) for q in range(states))
    costs = tuple(tuple(rng.randrange(-30, 51) for _ in offsets) for _ in range(states))

    def commands(t):
        return tuple((rng.randrange(symbols), rng.randrange(28, 65))
                     for _ in range(rng.randrange(44, 65)))

    return (nexts, costs), _requests(rng, states, 88, commands)


def _phase(rng):
    nexts = ((1,), (0,))
    costs = ((rng.randrange(10, 51),), (-rng.randrange(1, 15),))

    def commands(t):
        return tuple((0, rng.randrange(1500, 3201)) for _ in range(rng.randrange(1, 4)))

    return (nexts, costs), _requests(rng, 2, 80, commands)


def _levels(rng):
    states = 64
    goals = sorted(rng.sample(range(states), 4))
    speeds = [rng.randrange(1, 5) for _ in goals]
    nexts = tuple(tuple(q + max(-step, min(step, goal - q))
                        for goal, step in zip(goals, speeds)) for q in range(states))
    costs = tuple(tuple(8 - abs(goal - q) for goal in goals) for q in range(states))

    def commands(t):
        return tuple((rng.randrange(4), rng.randrange(140, 421))
                     for _ in range(rng.randrange(12, 21)))

    return (nexts, costs), _requests(rng, states, 80, commands)


def _gaps(rng):
    states, symbols = 49, 12
    nexts = tuple(tuple(rng.randrange(states) for _ in range(symbols)) for _ in range(states))
    costs = tuple(tuple(rng.randrange(-500, 501) for _ in range(symbols)) for _ in range(states))

    def commands(t):
        size = rng.randrange(30, 56)
        pause = rng.randrange(1, size)
        return tuple((rng.randrange(symbols), rng.randrange(1800, 3001) if j == pause
                      else rng.choice((1, 1, 2, 3, 4, 12, 64))) for j in range(size))

    return (nexts, costs), _requests(rng, states, 80, commands)


def _paths(rng):
    states, symbols = 93, 13
    columns = []
    for _ in range(symbols):
        order = rng.sample(range(states), states)
        repeat = rng.randrange(29, 89)
        column = [0] * states
        for src, dst in zip(order, order[1:] + [order[repeat]]):
            column[src] = dst
        columns.append(column)
    nexts = tuple(zip(*columns))
    costs = tuple(tuple(rng.randrange(-10**9, 10**9 + 1) for _ in columns) for _ in range(states))

    def commands(t):
        return tuple((rng.randrange(symbols), rng.randrange(475, 1381))
                     for _ in range(rng.randrange(4, 9)))

    return (nexts, costs), _requests(rng, states, 64, commands)


def _routines(rng):
    states, symbols = 24, 6
    nexts = tuple(tuple(rng.randrange(states) for _ in range(symbols)) for _ in range(states))
    costs = tuple(tuple(rng.randrange(-12, 30) for _ in range(symbols)) for _ in range(states))
    routines = [tuple((rng.randrange(symbols), rng.choice((160, 200, 320, 410)))
                      for _ in range(rng.randrange(12, 25))) for _ in range(5)]

    def commands(t):
        route = routines[rng.randrange(len(routines))]
        if t % 7 == 6:
            j = rng.randrange(len(route))
            return route[:j] + ((rng.randrange(symbols), rng.randrange(160, 411)),) + route[j + 1:]
        return tuple((symbol, length) for symbol, length in route)

    return (nexts, costs), _requests(rng, states, 90, commands)


def cases(seed):
    """Return a fixed-order mapping of names to (spec, requests)."""
    rng = Random(seed)
    return {
        "quick-turns": _turns(rng),
        "two-phase": _phase(rng),
        "settling-levels": _levels(rng),
        "mixed-gaps": _gaps(rng),
        "long-transients": _paths(rng),
        "routine-panel": _routines(rng),
    }
