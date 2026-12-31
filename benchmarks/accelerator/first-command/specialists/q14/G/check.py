"""Verify the cut formula by literal sums and a separate tiling argument."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("ribbon_application", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tiled(params, factors):
    # Start with one attachment, then enlarge the cube by tiling copies.
    base = params["wrap"] + 2 * params["drop"]
    rise, stagger = params["rise"], params["stagger"]
    side = 1
    total = base
    for factor in factors:
        enlarged = 0
        sites = side**3
        # In the old cube each bunch has side strips on average. Raising
        # a whole copy by dz extends every existing strip by 2*dz*rise.
        for dz in range(0, factor * side, side):
            old = total + 2 * dz * rise * sites * side
            for dr in range(0, factor * side, side):
                for dc in range(0, factor * side, side):
                    # Translating a copy adds dr+dc strips at each site.
                    # The first added index is the previous bunch size.
                    extra = dr + dc
                    mean_length = (
                        base + rise * (side - 1 + 2 * dz)
                        + stagger * (2 * side + extra - 1)
                    )
                    enlarged += old + sites * extra * mean_length
        total = enlarged
        side *= factor
    assert side == params["n"]
    return total


def checked(params):
    original = params.copy()
    result = solve(params)
    assert params == original and type(result) is int
    return result


def main(app):
    # Every combination of the four independently cycling dimensions.
    for seed in range(-210, 210):
        n = 2 + ((seed * 17) // 13) % 6
        params = app.generate(seed, n)
        result = checked(params)
        assert result == app.direct(params) == tiled(params, (n,))

    for seed in (-1, 0, 7, 10**20 + 3):
        for n in (0, 1):
            params = app.generate(seed, n)
            assert checked(params) == app.direct(params) == n * (
                params["wrap"] + 2 * params["drop"]
            )

    # Four strips start at index zero, three at one and one at two.
    # Raising the second level adds 50 mm to each of eight strips.
    assert checked(app.generate(0, 2)) == 2 * (4 * 230 + 3 * 238 + 246) + 8 * 50

    for seed, factors in (
        (51, (2,) * 39),
        (-115, (3,) * 25),
        (327, (5,) * 17),
        (419, (2, 5) * 12),
    ):
        n = 1
        for factor in factors:
            n *= factor
        params = app.generate(seed, n)
        assert checked(params) == tiled(params, factors)

    # A 105-seed shift changes only the wrap. Every strip gains the same
    # amount, including when the catalogue wraps back to its first size.
    n = 10**12 - 1
    for seed in (0, 3):
        first, second = app.generate(seed, n), app.generate(seed + 105, n)
        assert checked(second) - checked(first) == n**4 * (second["wrap"] - first["wrap"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload as the only argument.")
    main(load_application(sys.argv[1]))
