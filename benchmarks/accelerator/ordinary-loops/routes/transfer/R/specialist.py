"""Count simultaneous camera exposures by solving for the first shared tick."""


def total(top_start, top_stop, top_gap, side_start, side_stop, side_gap):
    start = max(top_start, side_start)
    stop = min(top_stop, side_stop)
    if start >= stop:
        return 0

    # At equal rates the cameras stay aligned or never meet.
    if side_gap == top_gap:
        if top_gap == 1:
            return stop - start
        if (top_start - side_start) % top_gap:
            return 0
        return 1 + (stop - 1 - start) // top_gap

    # Start with the first side exposure after both cameras have armed.
    tick = start + (side_start - start) % side_gap
    need = (top_start - tick) % top_gap

    # The top gap is at most ten, and the side gap exceeds it by at
    # most a quarter. Each side exposure thus advances the phase by
    # one or two ticks. A one-tick advance visits every phase in order.
    cycle = top_gap
    if side_gap - top_gap == 2:
        # Solve 2*j = need modulo top_gap. An even gap skips odd phases.
        # For an odd gap, add one full turn if needed before halving.
        if top_gap % 2 == 0:
            if need % 2:
                return 0
            cycle //= 2
        elif need % 2:
            need += top_gap
        need //= 2

    first = tick + need * side_gap
    if first >= stop:
        return 0
    return 1 + (stop - 1 - first) // (cycle * side_gap)
