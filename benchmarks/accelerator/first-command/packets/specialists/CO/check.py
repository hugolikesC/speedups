"""Differential and independent checks for the market reports."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected, (actual, expected)


def compare(app, jobs):
    original = deepcopy(jobs)
    expected = tuple(app.direct(*item) for item in jobs)
    result = solve(jobs)
    assert original == jobs
    exact(result, expected)
    return result


def check_prices(app):
    # Before, on and after tier boundaries, including repeated orders.
    orders = tuple((q, i % 5 + 1, i % 4 + 1, i % 4)
                   for i, q in enumerate((40, 1, 6, 3, 4, 5, 6, 10, 11,
                                         12, 18, 23, 28, 29, 30, 2, 7, 39)))
    orders = orders[:-1] + (orders[0],)
    tiers = ((4, 1, 2, 6), (6, 2, 4, 1), (11, 2, 1, 4), (16, 3, 3, 6),
             (21, 1, 3, 2), (25, 2, 1, 2), (29, 1, 4, 4))
    for size in (1, 6, 7, 18):
        for count in (1, 3, 4, 7):
            data = {"orders": orders[:size], "rebates": tiers[:count]}
            job = ("sum", app._REBATES, data)
            # Bill each actual crate separately, without interval lengths.
            cost = 0
            for qty, a, b, c in data["orders"]:
                for crate in range(1, qty + 1):
                    for first, x, y, z in data["rebates"]:
                        if first <= crate:
                            cost += a * x + b * y + c * z
            exact(compare(app, (job,)), (cost,))

    for n in range(19):
        data = {"n": n, "wrap": 12, "stems": 5, "base": 20, "gap": 3}
        value, = compare(app, (("ranges", app._SAMPLERS, data),))
        if n < 3:
            assert value == 0
        elif n == 3:
            assert value == 12 + 5 * (20 + 23 + 26)


def check_buckets(app):
    initial = (50, 15, 7, 0, -1000)
    for period in range(1, 5):
        matrices = []
        for i in range(period):
            sent = (16, 3, 4, 15)[i]
            matrices.append(((1, 0, 0, 1, 0, -sent),
                             (0, 0, 0, 0, 0, sent),
                             (0, 1, 0, 0, 0, 0),
                             (0, 0, 1, 0, 0, 0),
                             (0, 8 + 9*i, 0, -2 - i, 1, -25 - 25*i)))
        plan = tuple(matrices)
        # Index a dispatch history including three cohorts before day zero.
        history = [initial[3], initial[2], initial[1]]
        cash = initial[4]
        for ticks in range(121):
            job = ("step", "", (initial, plan, ticks))
            result, = solve((job,))
            assert sum(result[:4]) == sum(initial[:4])
            exact(result[1:], (history[ticks+2], history[ticks+1], history[ticks], cash))
            if ticks < 10 or ticks >= 118:
                compare(app, (job,))
            shift = plan[ticks % period]
            history.append(shift[1][5])
            cash += (shift[4][1] * history[ticks+2] +
                     shift[4][3] * history[ticks] + shift[4][5])


def check_routes(app):
    # Three circuits, including one with zero net collection.
    nxt = (1, 3, 0, 2, 1, 3, 7, 8, 11, 6, 9, 10, 10, 11, 15, 17, 14, 16)
    cost = (3, -5, 1, 1, 2, 3, -8, -2, 5, -4, -3, 1, 4, 6, 4, 1, 1, 2)
    queries = ((4, 0), (4, 1), (4, 5), (1, 4), (3, 8), (5, 200),
               (12, 1), (12, 7), (7, 6), (7, 12), (6, 200), (6, 200),
               (14, 4), (14, 8), (17, 199), (13, 0))
    answers, = compare(app, (("walk", "", (nxt, cost, queries)),))
    exact(answers[:5], ((4, 0), (1, 2), (1, 2), (1, 0), (3, 0)))
    exact(answers[6:10], ((10, 4), (10, -7), (7, -11), (7, -22)))
    exact(answers[10], answers[11])
    exact(answers[12:], ((14, 8), (14, 16), (15, 399), (13, 0)))


def main(path):
    spec = spec_from_file_location("market", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    compare(app, app.generate(0, 0))
    for i in range(180):
        compare(app, app.generate(i * 239 - 1307, 1 + i % 12))
    for seed in (-1, 0, 31, 2**65 + 17):
        batch = app.generate(seed, 128)
        saved = compare(app, batch)
        exact(solve(batch[::-1]), saved[::-1])
        exact(solve(batch[:51]) + solve(batch[51:]), saved)
    check_prices(app)
    check_buckets(app)
    check_routes(app)
    print("Market batch checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply workload.py as the sole argument")
    main(sys.argv[1])
