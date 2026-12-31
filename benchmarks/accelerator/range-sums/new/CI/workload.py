"""Squared interval errors for a drum sequencer transport test."""


def generate(seed, n):
    drift = (seed & 15) - 4
    curvature = 1 + ((seed >> 4) & 3)
    late, early, start = ("var", 0), ("var", 1), ("var", 2)
    separation = ("-", late, early)
    ages = ("-", ("+", late, early), ("*", 2, start))
    error = ("*", separation, ("+", drift, ("*", curvature, ages)))
    bounds = ((n,), (0, 1), (1, 0, 1))
    return bounds, ("*", error, error)


def direct(bounds, expr):
    ((n,), (base, step), (offset, late_weight, early_weight)) = bounds
    correction = expr[1][2]
    drift = correction[1]
    curvature = correction[2][1]
    start_factor = correction[2][2][2][1]
    total = 0
    for late in range(n):
        for early in range(base + step * late):
            separation = late - early
            combined = late + early
            for start in range(offset + late_weight * late + early_weight * early):
                error = separation * (drift + curvature * (combined - start_factor * start))
                total += error * error
    return total
