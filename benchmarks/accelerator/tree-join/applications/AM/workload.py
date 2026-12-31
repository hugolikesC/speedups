"""Synthetic venue calibration paths grouped by hall."""

from random import Random


def _catalogue(rng, capacity, model_limit):
    """Give each listed model a normal setting and up to two alternatives."""
    profiles = []
    models = []
    for model in range(1, model_limit + 1):
        if len(profiles) == capacity:
            break
        models.append(model)
        extra = min(rng.randrange(3), capacity - len(profiles) - 1)
        gains = (1, *rng.sample((-2, -1, 0, 2), extra))
        for mode, gain in enumerate(gains):
            profiles.append((gain, len(profiles) + 1, model, mode))
    return tuple(models), tuple(profiles)


def _zones(rng, first, end, low, high):
    """Use the first block number in each zone as its wiring label."""
    while first < end:
        size = min(end - first, rng.randint(low, high))
        yield from (first,) * size
        first += size


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer block count from 1 through 8192")
    rng = Random(seed)
    mic_models, mic_settings = _catalogue(rng, n, 7)
    box_models, box_settings = _catalogue(rng, n, 11)
    blocks, mics, speakers = [], [], []
    gains = (1, 1, 1, 1, 1, 1, 2, -1, -2, 0)

    first = 0
    hall = 0
    while first < n:
        hall += 1
        end = min(n, first + rng.randint(12, 36))
        banks = _zones(rng, first, end, 2, 5)
        buses = _zones(rng, first, end, 3, 6)
        usual_mic = rng.choice(mic_models)
        usual_box = rng.choice(box_models)
        for serial, (bank, bus) in enumerate(zip(banks, buses), first + 1):
            # Replacements can differ from the hall's standard hardware.
            mic = usual_mic if rng.randrange(5) else rng.choice(mic_models)
            box = usual_box if rng.randrange(5) else rng.choice(box_models)
            blocks.append((rng.choice(gains), bank, hall, bus))
            mics.append((rng.choice(gains), mic, serial, bank))
            speakers.append((rng.choice(gains), bus, box, serial))
        first = end

    # Inventory order is independent of the seating plan.
    rng.shuffle(mics)
    rng.shuffle(speakers)
    tables = (tuple(blocks), tuple(mics), mic_settings, tuple(speakers), box_settings)
    edges = ((0, 1, 3), (1, 1, 2), (0, 3, 1), (3, 2, 2))
    return tables, edges, 2
