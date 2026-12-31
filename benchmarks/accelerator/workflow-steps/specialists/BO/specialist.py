"""Exact playback cues for contiguous highlights, stories and previews."""

from itertools import accumulate


def _sparse(nxt, cost, queries):
    """Read just the relevant runs, including at most one complete reel."""
    answers = []
    for photo, steps in queries:
        elapsed = 0
        while steps:
            last = photo + steps - 1
            pos = photo
            while pos < last and nxt[pos] == pos + 1:
                pos += 1
            destination = nxt[pos]
            end = pos + 1
            charge = sum(cost[photo:end])
            if destination == photo:
                turns, extra = divmod(steps, end - photo)
                elapsed += turns * charge + sum(cost[photo:photo + extra])
                photo += extra
                break
            steps -= end - photo
            elapsed += charge
            photo = destination
        answers.append((photo, elapsed))
    return tuple(answers)


def solve(nxt, cost, queries):
    """Return the next photo and elapsed milliseconds for each cue in order."""
    if not queries:
        return ()
    if queries[0][1] <= 4 and all(k <= 4 for _, k in queries):
        short = []
        for photo, steps in queries:
            elapsed = 0
            for _ in range(steps):
                elapsed += cost[photo]
                photo = nxt[photo]
            short.append((photo, elapsed))
        return tuple(short)

    # With few cues an album scan avoids a catalogue-sized allocation.
    if len(queries) <= 2 or len(queries) * 128 <= len(nxt):
        return _sparse(nxt, cost, queries)

    prefix = list(accumulate(cost, initial=0))
    routes = []
    first = 0
    for end, destination in enumerate(nxt, 1):
        if destination == end:
            continue
        # Highlight runs wrap to their own first photo. Every other run
        # joins an earlier one, so its destination already has a descriptor.
        if destination == first:
            base = origin = gate = first
            period = end - first
            lap = prefix[end] - prefix[first]
            adjustment = 0
        else:
            _, gate, origin, adjustment, base, period, lap = routes[destination]
            # Rebase the destination's coordinates by the skipped gap.
            # A query starting at s enters the reel after gate-s holds.
            gate = end + max(0, gate - destination)
            origin += end - destination
            adjustment += prefix[end] - prefix[destination]
        route = (end, gate, origin, adjustment, base, period, lap)
        routes.extend([route] * (end - first))
        first = end

    answers = []
    append = answers.append
    for start, steps in queries:
        end, gate, origin, adjustment, base, period, lap = routes[start]
        stop = start + steps
        if stop >= gate:
            # stop-origin is the position measured from the reel's cover,
            # including complete turns. The adjustment accounts for jumps.
            turns, offset = divmod(stop - origin, period)
            target = base + offset
            elapsed = turns * lap + adjustment + prefix[target] - prefix[start]
        elif stop < end:
            target = stop
            elapsed = prefix[target] - prefix[start]
        else:
            # Exactly one jump, from a preview into a story still in progress.
            join = nxt[end - 1]
            target = join + stop - end
            elapsed = prefix[end] - prefix[start] + prefix[target] - prefix[join]
        append((target, elapsed))
    return tuple(answers)
