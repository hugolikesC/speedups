"""Synthetic platform displays and service-planning revisions."""

from copy import deepcopy
from random import Random


_STOPS = (
    "Arcade", "Copper Hill", "Café Quay", "Orchard & Mill",
    "East Glasshouse", "Timber Gardens", "Museum Steps", "Red Pier",
    "South Lock", "Basin Market", "Paper Wharf", "Bridge Court",
    "Fern Walk", "Old Tram Hall", "North Pavilion", "Harbour Gate",
)
_DIRECTIONS = ("→", "←")


def _displays(seed):
    rng = Random(seed)
    platforms = list(range(1, 9))
    runs = {}
    for p in platforms:
        gap = rng.randint(5, 8)
        start = rng.randrange(gap)
        services = []
        for i in range(10):
            route = 2 * (p - 1) + i % 2
            arrival = start + i * gap + rng.randrange(3)
            services.append((arrival, f"L{route + 1:02d}", _STOPS[route],
                             rng.randrange(5) != 0))
        runs[p] = services

    frames = []
    for now in range(22):
        # Two retries rebuild the same countdowns in a new report order.
        for _ in range(2 if now in (4, 14) else 1):
            table, values = {}, {}
            rng.shuffle(platforms)
            for p in platforms:
                upcoming = [s for s in runs[p] if s[0] >= now][:4]
                for row, (arrival, line, destination, accessible) in enumerate(upcoming, 1):
                    # One version per minute and platform row. Version zero
                    # is a recurring lift notice that replaces the last row.
                    if p == 3 and row == 4 and now in (5, 8, 11, 14):
                        version = 0
                        values[version] = {"notice": "Lift closed — use ramp B", "minutes": None}
                    else:
                        version = now * 32 + (p - 1) * 4 + row
                        values[version] = {"line": line, "to": destination,
                                           "minutes": arrival - now, "lowFloor": accessible}
                    for face in ("north", "south"):
                        if p == 6 and face == "south" and 9 <= now <= 11:
                            continue  # Screen offline for maintenance.
                        table[f"Platform {p} · {face} / row {row}"] = version
            frames.append((table, values))
    return frames


def _timetable(seed):
    rng = Random(seed)
    routes = [f"R{i:02d}" for i in range(1, 9)]
    plan, revisions, frames = {}, [], []

    def revise(key, row):
        plan[key] = len(revisions)
        revisions.append(row)

    def save():
        table = {f"{line} {direction} / {day}": version
                 for (line, direction, day), version in plan.items()}
        values = {v: deepcopy(revisions[v]) for v in dict.fromkeys(table.values())}
        frames.append((table, values))

    for line in routes:
        stops = rng.sample(_STOPS, 7)
        legs = [rng.randint(2, 8) for _ in range(6)]
        for direction in _DIRECTIONS:
            calls = [{"stop": stops[0], "offset": 0}]
            for stop, duration in zip(stops[1:], legs):
                calls.append({"stop": stop, "offset": calls[-1]["offset"] + duration})
            for day, hour, gaps in (("weekday", 6, (12, 15, 18)),
                                    ("saturday", 7, (20, 25, 30)),
                                    ("sunday", 8, (30, 40))):
                first = hour * 60 + rng.randrange(10)
                starts = list(range(first, 22 * 60, rng.choice(gaps)))
                revise((line, direction, day), {"calls": calls, "starts": starts, "note": None})
            stops, legs = stops[::-1], legs[::-1]
    save()

    # Try small changes to connection times in each direction. The review
    # saves either accept the draft or undo the outbound adjustment.
    trial = rng.sample(routes, 4)
    for i, line in enumerate(trial):
        outbound = (line, "→", "weekday")
        original = plan[outbound]
        for direction in _DIRECTIONS:
            key = (line, direction, "weekday")
            draft = deepcopy(revisions[plan[key]])
            shift = rng.randint(2, 6)
            draft["starts"] = [x + shift for x in draft["starts"]]
            revise(key, draft)
            save()
        if i % 2 == 0:
            plan[outbound] = original
        save()

    # A holiday starts as a copy of Sunday, with Saturday frequencies
    # selected on two of the trial routes.
    for line in routes:
        for direction in _DIRECTIONS:
            plan[line, direction, "holiday"] = plan[line, direction, "sunday"]
    save()
    for line in trial[:2]:
        for direction in _DIRECTIONS:
            plan[line, direction, "holiday"] = plan[line, direction, "saturday"]
        save()

    # A proposed diversion is approved only in the return direction.
    line = trial[0]
    for direction in _DIRECTIONS:
        key = (line, direction, "holiday")
        draft = deepcopy(revisions[plan[key]])
        draft["calls"][3]["stop"] = "Garden Gate (temporary)"
        for call in draft["calls"][3:]:
            call["offset"] += 3
        draft["note"] = "Bridge works — allow three extra minutes."
        revise(key, draft)
        save()
    plan[line, "→", "holiday"] = plan[line, "→", "saturday"]
    save()

    for line in routes:
        for direction in _DIRECTIONS:
            plan[line, direction, "festival"] = plan.pop((line, direction, "holiday"))
    save()
    for line in routes:
        for direction in _DIRECTIONS:
            del plan[line, direction, "festival"]
    save()
    return frames


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    """Return two complete, independent streams of full snapshots."""
    return {"m-station-displays": _displays(seed),
            "m-timetable-edits": _timetable(seed)}
