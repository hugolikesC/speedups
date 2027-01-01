"""Sum shuttle distances in metres by skipping repeated laps.

The first repeated stop closes a lap. Cumulative distances up to that
point give the length of a lap and the distance through any partial lap.
Small stop tables permit direct indexing. For large ones, store only the
stops visited so that a short route needs no network-wide initialization.
"""


def total(legs, start, next_stop, leg_metres):
    stop = start
    distance = 0
    # Short trips can be walked directly without building either table.
    if legs <= 8:
        for _ in range(legs):
            distance += leg_metres[stop]
            stop = next_stop[stop]
        return distance

    size = len(next_stop)
    if size <= 1024:
        first = [-1] * size
        prefix = [0] * (min(legs, size) + 1)
        for i in range(legs):
            entry = first[stop]
            if entry != -1:
                break
            first[stop] = i
            distance += leg_metres[stop]
            prefix[i + 1] = distance
            stop = next_stop[stop]
        else:
            return distance
    else:
        seen = {}
        prefix = [0]
        for i in range(legs):
            entry = seen.setdefault(stop, i)
            if entry != i:
                break
            distance += leg_metres[stop]
            prefix.append(distance)
            stop = next_stop[stop]
        else:
            return distance

    # Count all laps starting at entry, including the one just observed.
    # The prefix for the residual legs already includes the initial pickups.
    laps, remaining = divmod(legs - entry, i - entry)
    return laps * (distance - prefix[entry]) + prefix[entry + remaining]
