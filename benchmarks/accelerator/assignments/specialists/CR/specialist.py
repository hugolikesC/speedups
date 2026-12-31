"""Exact endpoint positions for the fixed three-layer scrolling step."""


def advance(state, ticks):
    if ticks == 0:
        return tuple(state)

    speed, ramp, _, clouds, _, hills, _, trees = state
    last = speed + ticks * ramp
    # Pair the first applied speed with the last. The numerator is even.
    distance = ticks * (speed + ramp + last) // 2
    previous = distance - last
    return (
        last, ramp,
        clouds - previous, clouds - distance,
        hills - 2 * previous, hills - 2 * distance,
        trees - 4 * previous, trees - 4 * distance,
    )
