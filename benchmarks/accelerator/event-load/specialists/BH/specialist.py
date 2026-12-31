"""Duration by nominal wattage for the stage lighting console."""

from collections import defaultdict


def _sparse(horizon, events):
    """Handle very short exports and ambiguous rounded track boundaries."""
    changes = defaultdict(int)
    for start, end, watts in events:
        if start != end:
            changes[start] += watts
            changes[end] -= watts
    totals = defaultdict(int)
    previous = load = 0
    for tick in sorted(changes):
        totals[load] += tick - previous
        load += changes[tick]
        previous = tick
    totals[load] += horizon - previous
    return tuple(sorted((w, d) for w, d in totals.items() if d))


def solve(horizon, events):
    """Return ordered wattage durations for a track-ordered console export."""
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n < 3:
        return _sparse(horizon, events)

    # Only the first track contains negative cues. Its odd positions
    # form a prefix of dimmers followed by exclusively positive records.
    lo, hi = 0, n // 2
    while lo < hi:
        mid = (lo + hi) // 2
        if events[2 * mid + 1][2] < 0:
            lo = mid + 1
        else:
            hi = mid
    dims = lo

    # After the last pair comes either the first rim or a last wash
    # without a dimmer. A rim starts before the first focus and the
    # unmatched wash cannot start until after the first focus ends.
    focus, release, _ = events[1]
    candidate = events[2 * dims][0]
    if candidate == focus == release:
        return _sparse(horizon, events)
    extra = candidate > focus
    scenes = dims + extra
    rim_base = 2 * dims + extra
    rims = spots = dims
    if extra:
        # The last wash may have its own rim before the first spotlight.
        if events[rim_base + dims][0] > focus:
            rims += 1
    else:
        # The last export may stop at the dimmer. An earlier accent can
        # coincide with the entire last focus only if both have zero width.
        last = 4 * dims - 1
        if last >= n or events[last][:2] != events[2 * dims - 1][:2]:
            spots -= 1
    spot_base = rim_base + rims
    pulse = spot_base + spots

    # Powers are multiples of ten. Two 4000 W washes and a 960 W
    # accent give an upper bound of 897 levels including darkness.
    dense = n >= 897
    totals = [0] * 8961 if dense else defaultdict(int)
    previous_end = idle = 0
    for scene in range(scenes):
        start, end, wash = events[2 * scene]
        if start > previous_end:
            idle += start - previous_end
            previous_end = start
        if scene + 1 < scenes:
            next_start, _, next_wash = events[2 * scene + 2]
        else:
            next_start, next_wash = horizon, 0

        # The overlap of two washes belongs to the earlier scene. The
        # next rim starts no earlier than this wash ends.
        right = end
        if next_start < end:
            totals[wash + next_wash] += end - next_start
            right = next_start

        if scene < rims:
            rim_start, rim_end, rim = events[rim_base + scene]
            rim_duration = rim_end - rim_start
            lit = wash + rim
            focused = 0
            if scene < dims:
                left, stop, dimmer = events[2 * scene + 1]
                focused = stop - left
                if focused:
                    spot = events[spot_base + scene][2] if scene < spots else 0
                    totals[lit + dimmer + spot] += focused
            totals[lit] += rim_duration - focused
            totals[wash] += right - previous_end - rim_duration
        else:
            # A trailing wash without a rim never has an accent.
            totals[wash] += right - previous_end
            previous_end = end
            break

        # Pulses start after the focus. Neither a rim boundary nor the
        # next wash start can split a one-unit pulse on the original clock.
        while pulse < n:
            a, b, watts = events[pulse]
            if a >= end:
                break
            pulse += 1
            if a == b:
                continue
            if a < rim_end:
                base = lit
            elif a < next_start:
                base = wash
            else:
                base = wash + next_wash
            length = b - a
            totals[base] -= length
            totals[base + watts] += length
        previous_end = end

    totals[0] += idle + horizon - previous_end
    if dense:
        return tuple((w, totals[w]) for w in range(0, len(totals), 10) if totals[w])
    return tuple(sorted((w, d) for w, d in totals.items() if d))
