"""A theater cue sheet and rehearsal questions about automatic triggers."""

import random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected at least one cue and a nonnegative request count")
    rng = random.Random(seed)
    links = [[] for _ in range(n)]
    scenes = []
    start = 0
    while start < n:
        stop = min(n, start + rng.randrange(12, 37))
        leads = []
        cue = start
        while cue < stop:
            leads.append(cue)
            end = min(stop, cue + rng.choice((1, 1, 2, 2, 2, 3, 3, 4)))
            if end - cue >= 3 and rng.randrange(6) == 0:
                # One lead starts a repeating sequence of lighting effects.
                for effect in range(cue, end - 1):
                    links[effect].append(effect + 1)
                links[end - 1].append(cue + 1)
            else:
                links[cue].extend(range(cue + 1, end))

            # Without a follow link, the next lead requires a manual start.
            if end < n:
                follow = rng.randrange(5) < 3 if end < stop else rng.randrange(4) == 0
                if follow:
                    links[rng.randrange(cue, end)].append(end)
            cue = end
        scenes.append((start, stop, tuple(leads)))
        start = stop

    requests = []
    for _ in range(q):
        start, stop, leads = rng.choice(scenes)
        kind = rng.randrange(10)
        if kind < 6:
            i = rng.randrange(len(leads))
            source = leads[i]
            bound = leads[i + 3] if i + 3 < len(leads) else stop
            target = rng.randrange(source + 1, bound) if source + 1 < bound else source
        elif kind < 9:
            source = rng.randrange(start, stop)
            target = rng.randrange(start, stop)
        else:
            source = rng.choice(leads)
            target = rng.randrange(n)
        requests.append((source, target))
    return tuple(map(tuple, links)), tuple(requests)
