"""Synthetic event-driven room telemetry and full solar meter uploads."""

from random import Random


class _Graph:
    def __init__(self, inputs):
        self.inputs = inputs
        self.nodes = []

    def add(self, fn, *parents):
        self.nodes.append((fn, parents))
        return self.inputs + len(self.nodes) - 1


def _sum(*items):
    return sum(items)


def _totals(graph, rows):
    return tuple(graph.add(_sum, *column) for column in zip(*rows))


def _temperature(value, goal):
    if value is None:
        return "offline"
    if value < goal - 15:
        return "cool"
    return "warm" if value > goal + 15 else "ok"


def _humidity(value):
    if value is None:
        return "offline"
    if value < 35:
        return "dry"
    return "humid" if value > 60 else "ok"


def _room(temperature, humidity, occupied):
    if temperature == "offline" or humidity == "offline":
        return "offline"
    if not occupied:
        return "idle"
    return humidity if temperature == "ok" else temperature


def _flag(status):
    return int(status in ("cool", "warm", "dry", "humid"))


def _lost(status):
    return int(status == "offline")


def _notice(occupied, flagged, missing):
    if flagged >= 2 and 3 * flagged >= occupied:
        return "both" if missing else "comfort"
    return "sensors" if missing else None


def _room_totals(graph, rows):
    totals = _totals(graph, rows)
    return totals + (graph.add(_notice, *totals),)


def _room_events(seed):
    rng = Random(seed)
    # Eight floor setpoints, followed by 64 temperature, humidity, use triples.
    live = [rng.choice((210, 215, 220)) for _ in range(8)]
    for room in range(64):
        live.extend((live[room // 8] + rng.randint(-20, 20),
                     rng.randint(32, 64), rng.randrange(2)))
    initial, frames = tuple(live), [{}]
    outages = rng.sample(range(64), 3)
    for tick in range(1, 96):
        phase = tick % 32
        if phase in (8, 11):
            room = outages[tick // 32]
            pos = 8 + 3 * room
            if phase == 8:
                edits = {pos: None, pos + 1: None}
            else:
                edits = {pos: live[room // 8] + rng.randint(-12, 12),
                         pos + 1: rng.randint(35, 60)}
        elif phase == 0:
            floor = rng.randrange(8)
            edits = {floor: live[floor] + rng.choice((-5, 5))}
        elif tick % 23 == 0:
            edits = {}
        elif tick % 13 == 0:
            pos = rng.randrange(8, len(live))
            edits = {pos: live[pos]}
        elif tick % 8 == 4:
            edits = {10 + 3 * r: 1 - live[10 + 3 * r] for r in rng.sample(range(64), 2)}
        else:
            pos = rng.randrange(8, len(live))
            if (pos - 8) % 3 == 2:
                edits = {pos: 1 - live[pos]}
            elif live[pos] is None:
                edits = {}
            else:
                reading = live[pos] + rng.choice((-2, -1, 1, 2))
                if (pos - 8) % 3 == 1:
                    reading = min(100, max(0, reading))
                edits = {pos: reading}
        for pos, value in edits.items():
            live[pos] = value
        frames.append(edits)
    return initial, frames


def _rooms(seed):
    initial, frames = _room_events(seed)
    graph = _Graph(len(initial))
    labels, floors = [], []
    for floor in range(8):
        rows = []
        for room in range(8):
            pos = 8 + 3 * (floor * 8 + room)
            temp = graph.add(_temperature, pos, floor)
            humid = graph.add(_humidity, pos + 1)
            label = graph.add(_room, temp, humid, pos + 2)
            labels.append(label)
            rows.append((pos + 2, graph.add(_flag, label), graph.add(_lost, label)))
        floors.append(_room_totals(graph, rows))
    building = _room_totals(graph, [floor[:3] for floor in floors])
    targets = building + tuple(x for floor in floors for x in floor) + tuple(labels)
    return initial, tuple(graph.nodes), targets, frames


def _factor(temperature):
    return 1_000_000 - 350 * (temperature - 250)


def _expected(sun, factor):
    return (5000 * sun * factor + 500_000_000) // 1_000_000_000


def _present(power):
    return int(power is not None)


def _watts(power):
    return 0 if power is None else power


def _matched(reference, reporting):
    return reference * reporting


def _low(output, reference):
    return int(reference >= 1000 and 5 * output < 4 * reference)


def _deficit(output, reference):
    return max(0, reference - output)


def _ratio(count, output, reference):
    if not count or reference < 1000 * count:
        return None
    return 1000 * output // reference


def _power_totals(graph, rows):
    totals = _totals(graph, rows)
    return totals + (graph.add(_ratio, *totals[:3]),)


def _uploads(seed):
    rng = Random(seed)
    efficiency = [rng.randint(910, 1010) for _ in range(96)]
    heat = [210] * 12
    frames = [{}]
    for tick in range(96):
        if tick == 45:
            frames.append(frames[-1].copy())  # Retransmitted upload.
            continue
        daylight = 70 + 850 * tick * (95 - tick) // (47 * 48)
        readings = []
        for zone in range(12):
            cloud = 350 if 24 + zone <= tick < 30 + zone else 0
            sun = max(0, daylight - cloud + rng.randint(-18, 18))
            heat[zone] = (3 * heat[zone] + 210 + 3 * sun // 10 + 2) // 4
            readings.extend((sun, heat[zone]))
            base = (sun * _factor(heat[zone]) + 100_000) // 200_000
            for channel in range(8):
                power = (base * efficiency[8 * zone + channel] + 500) // 1000
                power = max(0, power + rng.randint(-20, 20))
                if zone == 2 and 30 <= tick < 33:
                    power = None
                elif zone == 5 and channel == 0 and 55 <= tick < 66:
                    power = power * 55 // 100
                elif zone == 8 and channel == 2 and 68 <= tick < 72:
                    power = 0
                readings.append(power)
        if tick == 0:
            initial = tuple(readings)
        else:
            frames.append(dict(enumerate(readings)))
    return initial, frames


def _solar(seed):
    initial, frames = _uploads(seed)
    graph = _Graph(len(initial))
    zones = []
    for zone in range(12):
        pos = 10 * zone
        factor = graph.add(_factor, pos + 1)
        expected = graph.add(_expected, pos, factor)
        rows = []
        for meter in range(pos + 2, pos + 10):
            count = graph.add(_present, meter)
            output = graph.add(_watts, meter)
            reference = graph.add(_matched, expected, count)
            rows.append((count, output, reference, graph.add(_low, output, reference),
                         graph.add(_deficit, output, reference)))
        zones.append(_power_totals(graph, rows))
    fleet = _power_totals(graph, [zone[:5] for zone in zones])
    targets = fleet + tuple(x for zone in zones for x in zone)
    return initial, tuple(graph.nodes), targets, frames


def cases(seed: int) -> dict[str, tuple]:
    return {"o-room-comfort": _rooms(seed), "o-solar-output": _solar(seed)}
