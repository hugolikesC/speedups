"""Search half-hourly current reports from fictional coastal stations.

Each page shows an excerpt from one station log. A review mixes station names,
flow and tide readings, and timestamped observations. Some proposed readings
reverse the flow or change the speed at a specific station and time. Broader
queries can match the same conditions on other days.
"""

from random import Random


FEATURES = ("Kelp", "Oyster", "Tern", "Reed", "Otter", "Seal", "Gull", "Coral")
SITES = ("Bar", "Narrows", "Reach", "Sound", "Inlet", "Spit", "Shoal", "Pass")
COMPASS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def _wave(tick):
    # The current reverses after each half of a twelve-hour tidal cycle.
    half, step = divmod(tick % 24, 12)
    return (1 if half == 0 else -1) * step * (12 - step)


def generate(seed, count, length, terms):
    rng = Random(seed)
    names = rng.sample([f"{a} {b}" for a in FEATURES for b in SITES], 24)
    stations = [(name, rng.randrange(24), rng.randrange(8), rng.randint(1, 4))
                for name in names]
    ticks = [rng.randrange(48) for _ in names]
    files, records = [], []
    for page in range(count):
        index = page % len(stations)
        name, lag, bearing, gain = stations[index]
        data = bytearray()
        for _ in range(length // 32 + 1):
            tick = ticks[index]
            ticks[index] += 1
            day, slot = divmod(tick, 48)
            stamp = f"Day {day+1:03d} {slot//2:02d}:{slot%2*30:02d}Z"
            flow = _wave(tick + lag) * gain
            # Water level peaks a quarter cycle after maximum flood.
            height = 180 + 3 * _wave(tick + lag - 6) + rng.randint(-3, 3)
            state, speed = "slack", 0
            if flow:
                heading = bearing if flow > 0 else (bearing + 4) % 8
                state = ("flood " if flow > 0 else "ebb ") + COMPASS[heading]
                speed = abs(flow) + rng.randint(-2, 2)
            line = f"{stamp} | {name} | {state} {speed} cm/s | tide {height} cm\n"
            data.extend(line.encode("ascii"))
            if len(data) <= length:
                records.append((stamp, name, state, speed, height))
            if len(data) >= length:
                break
        files.append(bytes(data[:length]))

    # Each complete station and time pair identifies just one observation.
    words = []
    for i, record in enumerate(rng.sample(records, terms)):
        stamp, name, state, speed, height = record
        key = f"{stamp} | {name} | "
        opposite = "ebb" if state.startswith("flood") else "flood"
        reading = f"{state} {speed} cm/s"
        term = (
            key + state,
            key + opposite,
            key + reading,
            key + f"{state} {speed+1} cm/s",
            name,
            f"{name} | {reading}",
            f"{reading} | tide {height} cm",
            f"{name} | {opposite}",
        )[i % 8]
        words.append(term.encode("ascii"))
    rng.shuffle(words)
    return tuple(files), tuple(words)
