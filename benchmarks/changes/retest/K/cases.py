"""Generated meter revisions and live conveyor scan histories."""
from random import Random


def _peak(request, read):
    """Largest complete 15-minute mean in the hour ending at a chart point."""
    site, _, edge = request.rpartition("@")
    if not site or not 1 <= len(edge) <= 3 or not edge.isascii() or not edge.isdigit():
        return None
    end = int(edge)
    if not 12 <= end <= 288:
        return None

    oldest = previous = best = None
    for slot in range(end - 12, end):
        suffix = f"{site}/{slot}"
        watts = read("main/" + suffix)
        if watts is None:
            watts = read("backup/" + suffix)
        if type(watts) is not int or watts < 0:
            watts = None
        elif oldest is not None and previous is not None:
            total = oldest + previous + watts
            if best is None or total > best:
                best = total
        oldest, previous = previous, watts
    return None if best is None else (best + 1) // 3


def _meters(rng):
    sites = ("cold-room", "press", "oven")
    initial = {}
    for j, site in enumerate(sites):
        for slot in range(96, 153):
            load = 900 + 400 * j + (1300 if slot >= 102 + 3 * j else 0)
            initial[f"main/{site}/{slot}"] = load + rng.randrange(-220, 221)

    frames = []
    # The chart moves by one column between reviews. The flagged blocks
    # occupy disjoint quarters so every original spike is in the initial data.
    for review in range(9):
        edge = 108 + 3 * review
        chart = [f"{site}@{end}" for site in sites for end in range(edge, edge + 24, 3)]
        if not review:
            frames.append(({}, chart.copy()))
        site = rng.choice(sites)
        remove, estimate, restore = {}, {}, {}
        for slot in range(edge + 6, edge + 6 + rng.randrange(1, 4)):
            main = f"main/{site}/{slot}"
            backup = f"backup/{site}/{slot}"
            corrected = initial[main]
            initial[main] += rng.randrange(1800, 4401)
            remove[main] = None
            estimate[backup] = corrected + rng.randrange(-120, 121)
            restore[main] = corrected
            restore[backup] = None
        for delta in (remove, estimate, restore):
            frames.append((delta, chart.copy()))
    return initial, frames


def _age(lane, read):
    """Seconds since the last accepted scan, measured at the minute boundary."""
    through = read("closed")
    if type(through) is not int or not 14 <= through < 1440:
        return None
    for offset in range(15):
        events = read(f"events/{lane}/{through - offset}")
        if type(events) is bytes:
            for event in reversed(events):
                if event < 60:
                    return 60 * (offset + 1) - event
    return None


def _packet(events):
    # The low six bits give the second. Bit 6 marks a rejected scan.
    return bytes(sorted(events, key=lambda x: x & 63))


def _scans(rng):
    lanes = [f"lane-{i:02}" for i in range(36)]
    live = {}
    frames = []
    for minute in range(466, 517):
        delta = {"closed": minute}
        for index, lane in enumerate(lanes):
            expired = f"events/{lane}/{minute - 15}"
            if expired in live:
                delta[expired] = None
                del live[expired]
            if rng.random() < (0.10, 0.32, 0.60, 0.91)[index % 4]:
                k = f"events/{lane}/{minute}"
                packet = _packet(rng.randrange(60) + (64 if rng.random() < 0.2 else 0)
                                 for _ in range(rng.randrange(1, 4)))
                live[k] = delta[k] = packet
        if minute == 480:
            initial = {"closed": minute, **live}
            frames.append(({}, lanes.copy()))
        elif minute > 480:
            frames.append((delta, lanes.copy()))
            if rng.random() < 0.35:
                # A delayed successful scan joins the right minute in time order.
                k = f"events/{rng.choice(lanes)}/{minute - rng.randrange(1, 8)}"
                live[k] = _packet((*live.get(k, b""), rng.randrange(60)))
                frames.append(({k: live[k]}, lanes.copy()))
    return initial, frames


def cases(seed):
    """Yield two independent streams in a stable order, each with fresh containers."""
    source = Random(seed)
    yield "k-meter-peak", _peak, *_meters(Random(source.getrandbits(64)))
    yield "k-scan-age", _age, *_scans(Random(source.getrandbits(64)))
