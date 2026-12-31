"""Painted vehicle parking area on a ferry deck in square decimetres."""

from random import Random


SOURCE = "sum(0 if aisle_a*x*x + aisle_b*x + aisle_c == 0 else 10 * ((lanes - (1 if well_a*x*x + well_b*x + well_c < 0 else 0)) * freight_dm + (2 * car_dm if beam_a*x*x + beam_b*x + beam_c >= 0 else 0)) for x in range(n))"


def generate(seed, n):
    draw = Random(seed).randrange
    last = max(n - 1, 0)
    # A parabolic score for deck width must reach a fraction of last squared.
    threshold = (last * last * (10 + draw(10)) + 99) // 100
    near_lip = n * (31 + draw(8)) // 100
    far_lip = n * (52 + draw(9)) // 100
    fore = n * (17 + draw(12)) // 100
    aft = n * (65 + draw(16)) // 100
    return {
        "n": n,
        "lanes": 2 + draw(4),
        "freight_dm": 30 + draw(6),
        "car_dm": 23 + draw(5),
        "aisle_a": 1,
        "aisle_b": -(fore + aft),
        "aisle_c": fore * aft,
        "well_a": 1,
        "well_b": -(near_lip + far_lip),
        "well_c": near_lip * far_lip,
        "beam_a": -1,
        "beam_b": last,
        "beam_c": -threshold,
    }


def direct(params):
    n = params["n"]
    lanes = params["lanes"]
    freight_dm = params["freight_dm"]
    car_dm = params["car_dm"]
    aisle_a = params["aisle_a"]
    aisle_b = params["aisle_b"]
    aisle_c = params["aisle_c"]
    well_a = params["well_a"]
    well_b = params["well_b"]
    well_c = params["well_c"]
    beam_a = params["beam_a"]
    beam_b = params["beam_b"]
    beam_c = params["beam_c"]
    return sum(0 if aisle_a*x*x + aisle_b*x + aisle_c == 0 else 10 * ((lanes - (1 if well_a*x*x + well_b*x + well_c < 0 else 0)) * freight_dm + (2 * car_dm if beam_a*x*x + beam_b*x + beam_c >= 0 else 0)) for x in range(n))
