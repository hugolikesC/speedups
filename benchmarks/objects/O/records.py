"""A mobile equipment panel on two inspection rounds of a circular exhibition."""

from random import Random


def _nearby(step, count):
    # Distances are measured in half-stations. Break ties in favour of the
    # station ahead of the inspector, including at a midpoint between stops.
    circumference = 2 * count

    def distance(station):
        forward = (2 * station - step) % circumference
        return min(forward, circumference - forward), forward

    return sorted(range(count), key=distance)[:9]


def cases(seed: int):
    rng = Random(seed)
    halls = ("Amber", "Indigo", "Coral", "Jade", "Silver", "Violet")
    displays = ("Écho", "潮", 'Wave "B"', "Río", "Welle", "Orbit 🪐")
    stations = tuple(f"{hall} / {display}" for hall in halls for display in displays)
    units = ("beacon", "button", "speaker")
    count = len(stations) * len(units)
    battery = [1 + int(100 * rng.random()) for _ in range(count)]
    online = [rng.random() >= 0.06 for _ in range(count)]
    frames = []

    for step in range(4 * len(stations)):
        # Battery and link changes can occur anywhere, including off screen.
        if step and step % 2 == 0:
            unit = int(count * rng.random())
            battery[unit] = max(0, battery[unit] - 1)
            if battery[unit] == 0:
                online[unit] = False
        if step and step % 11 == 0:
            online[int(count * rng.random())] = False

        # On departure, resolve at most one fault at the station just visited.
        if step % 2:
            first = (step // 2 % len(stations)) * len(units)
            for unit in range(first, first + len(units)):
                if not online[unit] or battery[unit] <= 15:
                    online[unit] = True
                    if battery[unit] <= 15:
                        battery[unit] = 100
                    break

        record = {}
        for station in _nearby(step, len(stations)):
            for offset, kind in enumerate(units):
                unit = station * len(units) + offset
                prefix = f"{stations[station]} / {kind} / "
                record[prefix + "online"] = online[unit]
                record[prefix + "battery_pct"] = battery[unit] if online[unit] else None
                if not online[unit]:
                    record[prefix + "task"] = "Check radio link"
                elif battery[unit] <= 15:
                    record[prefix + "task"] = "Replace battery"
        frames.append(record)

    return {"equipment-rounds": frames}
