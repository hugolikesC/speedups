"""Synthetic scooter disc brake clearance variation at two pad stations."""

from random import Random


def _offset(rng, spread):
    return rng.randint(0, spread) - rng.randint(0, spread)


def _faces(rng, shift, width, tilt):
    # One axial coordinate system for the left and right faces at both ends.
    centre = _offset(rng, shift)
    half = _offset(rng, width)
    slope = _offset(rng, tilt)
    entry = half + _offset(rng, 2)
    exit_ = half + _offset(rng, 2)
    return (centre - slope - entry, centre - slope + entry,
            centre + slope - exit_, centre + slope + exit_)


def _mount(rng):
    # The bracket and its matched shim stay together in every combination.
    bracket = _offset(rng, 24)
    shim = -bracket + _offset(rng, 6)
    lean = _offset(rng, 5)
    taper = _offset(rng, 2)
    return bracket - lean, shim - taper, bracket + lean, shim + taper


def _station(index):
    # Signed changes from nominal gap. The two gaps open in opposite directions.
    shift = ("+", ("col", 2, index), ("col", 2, index + 1))
    left_pad = ("+", ("col", 1, index), shift)
    right_pad = ("+", ("col", 1, index + 1), shift)
    left_error = ("-", ("col", 0, index), left_pad)
    right_error = ("-", right_pad, ("col", 0, index + 1))
    return ("+", ("*", left_error, left_error), ("*", right_error, right_error))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 samples per lot")
    rng = Random(seed)
    rotors = tuple(_faces(rng, 18, 6, 4) for _ in range(n))
    calipers = tuple(_faces(rng, 12, 15, 5) for _ in range(n))
    mounts = tuple(_mount(rng) for _ in range(n))
    return (rotors, calipers, mounts), ("+", _station(0), _station(2))
