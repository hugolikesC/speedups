"""Compare the specialist with the supplied three-loop comprehension."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def check(direct, data, known=None):
    original = data.copy()
    expected = direct(data)
    if known is not None:
        assert expected == known
    answer = solve(data)
    assert type(answer) is int and answer == expected, (data, answer, expected)
    assert data == original


def examples(direct):
    # Crew rates cancel, but their products with walking times do not.
    data = {
        "jobs": ((2, 3, 0, 0),),
        "crews": ((5, 10, 5, 5), (7, 4, -5, -5)),
        "kits": ((1, 2, 3, 4), (5, 6, 7, 8)),
    }
    check(direct, data, 200)
    for name in data:
        check(direct, {**data, name: ()}, 0)

    # A zero combined wage leaves both road and supply charges in the invoice.
    data["jobs"] = ((2, 3, 4, 10),)
    data["crews"] = ((8, 2, 5, -5),) * 2
    check(direct, data, 136)


def random_inputs(direct):
    for seed in range(300):
        rng = Random(seed)
        tables = {}
        for name in ("jobs", "crews", "kits"):
            rows = []
            for _ in range(rng.randint(1, 6)):
                if rows and rng.randrange(4) == 0:
                    row = rng.choice(rows)
                elif rng.randrange(4) == 0:
                    row = (rng.choice((-1_000_000, -2, 0, 3, 1_000_000)),) * 4
                elif rng.randrange(2):
                    row = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4))
                else:
                    row = tuple(rng.randint(-6, 6) for _ in range(4))
                rows.append(row)
            rng.shuffle(rows)
            tables[name] = tuple(rows)
        if seed % 10 == 0:
            tables[("jobs", "crews", "kits")[(seed // 10) % 3]] = ()
        check(direct, tables)


def large():
    # Every choice takes 4v² + v minutes, costs 2v per minute and adds
    # v² - v in supplies and road charges. No combination is enumerated.
    v = 1_000_000
    j, c, k = 8192, 4093, 8111
    data = {
        "jobs": ((v, -v, v, -v),) * j,
        "crews": ((v, v, v, v),) * c,
        "kits": ((v, v, v, v),) * k,
    }
    expected = j * c * k * (8 * v**3 + 3 * v**2 - v)
    answer = solve(data)
    assert type(answer) is int and answer == expected > 2**64


def main():
    spec = spec_from_file_location("trail_application", sys.argv[1])
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (0, 3, 17, 92):
        for n in (1, 4, 7, 16, 32):
            check(app.direct, app.generate(seed, n))
    examples(app.direct)
    random_inputs(app.direct)
    large()
    print("20 application inputs, 300 random inputs and analytic checks passed.")


if __name__ == "__main__":
    main()
