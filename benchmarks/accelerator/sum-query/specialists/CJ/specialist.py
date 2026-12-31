"""Sum screen-seconds over matching titles, cards, walls and runs."""


def _card_events(titles, cards):
    # Unique title IDs need only one scalar per ID. Check before relying on it.
    dwell = {row[0]: row[1] for row in titles}
    unique = len(dwell) == len(titles)
    if not unique:
        dwell.clear()
        for ident, seconds, _, _ in titles:
            count, total = dwell.get(ident, (0, 0))
            dwell[ident] = count + 1, total + seconds

    # One event holds card count, dwell, screen loops and weighted fade.
    events = {}
    for ident, height, extra, _ in cards:
        base = dwell.get(ident)
        if base is None:
            continue
        if unique:
            count = 1
            seconds = base + extra
        else:
            count, total = base
            seconds = total + count * extra
        bucket = events.get(height)
        if bucket is None:
            events[height] = [count, seconds, 0, 0]
        else:
            bucket[0] += count
            bucket[1] += seconds
    return events


def solve(data):
    titles, cards = data["titles"], data["cards"]
    walls, runs = data["walls"], data["runs"]
    if not titles or not cards or not walls or not runs:
        return 0

    events = _card_events(titles, cards)
    if not events:
        return 0

    zones = {}
    for zone, loops, fade, _ in runs:
        repeats, overlap = zones.get(zone, (0, 0))
        zones[zone] = repeats + loops, overlap + loops * fade
    for zone, height, screens, _ in walls:
        weights = zones.get(zone)
        if weights is None:
            continue
        repeats, overlap = weights
        bucket = events.get(height)
        if bucket is None:
            events[height] = [0, 0, screens * repeats, screens * overlap]
        else:
            bucket[2] += screens * repeats
            bucket[3] += screens * overlap

    count = seconds = answer = 0
    for height in sorted(events):
        added, dwell, repeats, overlap = events[height]
        # Equal heights qualify, so add this height before charging its walls.
        count += added
        seconds += dwell
        answer += seconds * repeats - count * overlap
    return answer
