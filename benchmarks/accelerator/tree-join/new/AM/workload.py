"""Synthetic shot-level audit of material changes in a simulation replay."""

from random import Random


def _render_passes(rng, limit):
    """A material always has a surface pass, sometimes shadows and reflections."""
    rows = []
    for material in range(rng.randint(12, 36)):
        shader = rng.randrange(5)
        costs = (2 if shader >= 3 else 1, 1, 2)
        stages = rng.choice((1, 1, 2, 2, 2, 3))
        for stage in range(stages):
            rows.append((costs[stage], material, stage, shader))
            if len(rows) == limit:
                return tuple(rows)
    return tuple(rows)


def _assignments(rng, obj, materials, budget):
    """Keep unchanged slots once and give replacements both signs."""
    slots = min(budget, rng.choice((1, 1, 1, 2, 2, 3)))
    spare = budget - slots
    for slot in range(slots):
        old = rng.randrange(materials)
        edit = rng.randrange(10)
        if edit < 3 and spare and materials > 1:
            new = (old + rng.randrange(1, materials)) % materials
            yield (-1, slot, old, obj)
            yield (1, slot, new, obj)
            spare -= 1
        else:
            change = 1 if edit == 3 else -1 if edit == 4 else 0
            yield (change, slot, old, obj)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 object observations")
    rng = Random(seed)
    passes = _render_passes(rng, n)
    materials = passes[-1][1] + 1
    frames = {}
    observations, tags, bindings = [], [], []
    shot = start = obj = 0

    while len(observations) < n:
        shot += 1
        camera = rng.randrange(4)
        length = rng.randint(24, 48)
        for _ in range(rng.randint(12, 32)):
            if len(observations) == n:
                break
            obj += 1
            duration = min(rng.randint(6, 20), n - len(observations))
            entry = start + rng.randrange(length - duration + 1)
            hidden = rng.randrange(duration)
            gap = rng.randrange(1, 4) if rng.randrange(4) == 0 else 0
            for age in range(duration):
                frame = entry + age
                if frame not in frames:
                    ticks = 2 if rng.randrange(8) == 0 else 1
                    frames[frame] = (ticks, frame, shot, camera)
                visible = 0 if hidden <= age < hidden + gap else 1
                observations.append((visible, obj, age, frame))

            # A truncated final track has room for fewer metadata records.
            tag_count = min(duration, rng.choice((1, 1, 2, 2, 3)))
            for rank, tag in enumerate(rng.sample(range(16), tag_count)):
                tags.append((2 if tag < 3 else 1, tag, obj, rank))
            bindings.extend(_assignments(rng, obj, materials, duration))
        start += length

    timeline = tuple(frames[k] for k in sorted(frames))
    observations.sort(key=lambda row: row[3])
    tables = timeline, tuple(observations), tuple(tags), tuple(bindings), passes
    edges = ((0, 1, 3), (1, 1, 2), (1, 1, 3), (3, 2, 1))
    return tables, edges, 2
