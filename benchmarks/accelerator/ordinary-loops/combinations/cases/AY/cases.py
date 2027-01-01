"""Two projectors cycle through the same colour chart during calibration.

A second is usable when both show the same colour. Different dwell times
can put the projectors out of step. Charging for mismatches and sampling
at a wider interval put multipliers in different parts of the calculation.
An empty run skips the divisions but still requires valid argument binding.
"""


def usable(n, left=7, right=11, colours=5):
    return sum(
        (t // left) % colours == (t // right) % colours
        for t in range(n)
    )


def mismatches(n, /, left=8, *, right):
    return sum(
        (t // left) % 4 != (t // right) % 4
        for t in range(n)
    )


def mismatch_cost(n, left, right, rate):
    return rate * sum(
        (t // left) % 6 != (t // right) % 6
        for t in range(n)
    )


def sampled(n, left, right, spacing):
    return sum(
        (t * spacing // left) % 5 == (t * spacing // right) % 5
        for t in range(n)
    )


def cases():
    large = 2**96 + 17
    return (
        (usable, (701,), {}),
        (usable, (), {"colours": 48, "right": 200, "n": 913, "left": 199}),
        (usable, (0, None, 0, 0), {}),
        (usable, (510, None, 0, 0), {}),
        (usable, (510, 3, None, 0), {}),
        (usable, (499, 5, 0, 6), {}),
        (usable, (502.0,), {}),
        (usable, (615, 2.5, 6, 4), {}),
        (usable, (601, True, 2, True), {}),
        (usable, (-5, 0, 0, 0), {}),
        (usable, (589, -2, 3, 4), {}),
        (mismatches, (721, 7), {"right": 5}),
        (mismatches, (600,), {"right": 8}),
        (mismatches, (), {"n": 600, "right": 8}),
        (mismatches, (0,), {}),
        (mismatches, (510, 8, 8), {}),
        (mismatches, (510, 8), {"left": 7, "right": 8}),
        (mismatch_cost, (618, 7, 11), {"rate": large}),
        (mismatch_cost, (0, 0, 0, None), {}),
        (mismatch_cost, (11, 1, 2, "*"), {}),
        (sampled, (511, 7, 11, -large), {}),
        (sampled, (517, 3, 13), {"spacing": 0}),
    )
