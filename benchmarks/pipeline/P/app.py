"""Hourly depot charging, grid imports and incremental electricity expenses."""
import json
from itertools import chain
from operator import add, mul, sub
from random import Random


_HOURS = 24
_DEPOTS = 8
_STRIDE = 5 + 3 * _HOURS
_FIELDS = ("charged_kwh", "pending_kwh", "import_kwh", "spill_kwh",
           "peak_kw", "energy_cents", "demand_cents", "total_cents")
_RATES = (11, 10, 9, 9, 10, 12, 15, 19, 21, 18, 15, 13,
          12, 12, 14, 17, 22, 28, 31, 29, 23, 18, 15, 13)
_SUN = (0, 0, 0, 0, 0, 0, 5, 20, 45, 65, 80, 95,
        100, 95, 80, 60, 35, 15, 5, 0, 0, 0, 0, 0)
_RETURNS = (8, 6, 4, 2, 2, 4, 8, 12, 20, 35, 40, 36,
            50, 30, 24, 30, 50, 140, 180, 160, 110, 80, 60, 40)


def _base(depot):
    return _HOURS + depot * _STRIDE


def _solar(depot, sky):
    return [(90 + 12 * depot) * light * sky // 10_000 for light in _SUN]


def _plans(seed):
    pick = Random(seed).randint
    contracts = []
    for _ in range(_DEPOTS):
        limit = pick(125, 180)
        contracts.append((limit, pick(95, 180), pick(85, limit), pick(850, 1700)))

    def prices():
        shift = pick(-2, 4)
        return [p + shift + pick(-2, 2) for p in _RATES]

    def scenario():
        values = prices()
        sky, traffic = pick(55, 100), pick(75, 135)
        for d, contract in enumerate(contracts):
            # Carry-in, feeder and charger limits, prior peak, fee per kW.
            values.extend((pick(30, 260), *contract))
            values.extend((42 if 6 <= h < 20 else 20) + 3 * d + pick(-5, 5)
                          for h in range(_HOURS))
            values.extend(_solar(d, sky))
            # The depots run different dispatch shifts on a repeating daily profile.
            shift = (-2, -1, 1, 2)[d % 4]
            values.extend(_RETURNS[(h - shift) % _HOURS] * (75 + 8 * d) * traffic // 10_000
                          + pick(0, 8) for h in range(_HOURS))
        return values

    state = scenario()
    initial = tuple(state)
    frames = [{}]

    def update(pairs):
        edits = {i: value for i, value in pairs if state[i] != value}
        for i, value in edits.items():
            state[i] = value
        frames.append(edits)

    def reschedule():
        # Shift part of a group of returning vehicles by one hour.
        src = _base(pick(0, _DEPOTS - 1)) + 5 + 2 * _HOURS + pick(9, 22)
        dst = src + (-1 if pick(0, 1) else 1)
        amount = state[src] // pick(2, 4)
        update(((src, state[src] - amount), (dst, state[dst] + amount)))

    for trial in range(12):
        if trial:
            update(enumerate(scenario()))
        reschedule()
        bank = _base(pick(0, _DEPOTS - 1)) + 2
        normal = state[bank]
        update(((bank, normal // 2),))
        update(enumerate(prices()))
        update(((_base(pick(0, _DEPOTS - 1)), pick(30, 260)),))
        sky = pick(25, 100)
        update((i, x) for d in range(_DEPOTS)
               for i, x in enumerate(_solar(d, sky), _base(d) + 5 + _HOURS))
        update(((bank, normal),))
        reschedule()
    return initial, frames


def _grant(waiting, bank, feeder, native):
    return min(waiting, bank, max(0, feeder - native))


def _positive(x):
    return max(0, x)


def _surplus(x):
    return max(0, -x)


def _sum(*values):
    return sum(values)


def _demand_fee(peak, prior, rate):
    return max(0, peak - prior) * rate


def case(seed: int):
    initial, frames = _plans(seed)
    nodes = []

    def node(fn, *parents):
        nodes.append((fn, parents))
        return len(initial) + len(nodes) - 1

    reports, profiles = [], []
    for d in range(_DEPOTS):
        first = _base(d)
        pending, feeder, bank, prior, rate = range(first, first + 5)
        grants, imports, spills, costs = [], [], [], []
        for hour in range(_HOURS):
            load = first + 5 + hour
            native = node(sub, load, load + _HOURS)
            waiting = node(add, pending, load + 2 * _HOURS)
            grant = node(_grant, waiting, bank, feeder, native)
            pending = node(sub, waiting, grant)
            meter = node(add, native, grant)
            grid = node(_positive, meter)
            grants.append(grant)
            imports.append(grid)
            spills.append(node(_surplus, meter))
            costs.append(node(mul, grid, hour))

        peak = node(max, *imports)
        energy = node(_sum, *costs)
        demand = node(_demand_fee, peak, prior, rate)
        reports.append((node(_sum, *grants), pending, node(_sum, *imports), node(_sum, *spills),
                        peak, energy, demand, node(add, energy, demand)))
        profiles.append(imports)

    hourly = tuple(node(_sum, *column) for column in zip(*profiles))
    fleet = tuple(node(max, *hourly) if field == "peak_kw" else node(_sum, *column)
                  for field, column in zip(_FIELDS, zip(*reports)))
    targets = tuple(chain.from_iterable(reports)) + fleet + hourly
    labels = [f"depot/{d + 1:02d}" for d in range(_DEPOTS)] + ["fleet"]
    names = tuple(f"{label}/{field}" for label in labels for field in _FIELDS)
    names += tuple(f"fleet/hour/{hour:02d}/import_kwh" for hour in range(_HOURS))
    return initial, tuple(nodes), targets, names, frames


class _Direct:
    def __init__(self, initial, names):
        self.inputs = list(initial)
        self.order = sorted((name, i) for i, name in enumerate(names))
        self.encode = json.JSONEncoder(ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode

    def apply(self, edits):
        data = self.inputs
        for i, value in edits.items():
            data[i] = value

        prices = data[:_HOURS]
        reports, profiles = [], []
        for first in range(_HOURS, len(data), _STRIDE):
            start = first + 5
            opening, feeder, bank, prior, rate = data[first:start]
            loads = data[start:start + _HOURS]
            solar = data[start + _HOURS:start + 2 * _HOURS]
            arrivals = data[start + 2 * _HOURS:first + _STRIDE]
            pending, spilled = opening, 0
            imports = []
            for load, sun, incoming in zip(loads, solar, arrivals):
                pending += incoming
                native = load - sun
                headroom = feeder - native
                power = min(pending, bank, headroom if headroom > 0 else 0)
                pending -= power
                meter = native + power
                if meter < 0:
                    spilled -= meter
                    meter = 0
                imports.append(meter)

            charged = opening + sum(arrivals) - pending
            peak = max(imports)
            energy = sum(map(mul, imports, prices))
            demand = max(0, peak - prior) * rate
            reports.append((charged, pending, sum(imports), spilled, peak, energy, demand, energy + demand))
            profiles.append(imports)

        hourly = tuple(map(sum, zip(*profiles)))
        fleet = list(map(sum, zip(*reports)))
        fleet[4] = max(hourly)  # Simultaneous peak across all sites.
        output = tuple(chain.from_iterable(reports)) + tuple(fleet) + hourly
        rows = [(name, output[i]) for name, i in self.order]
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names):
    return _Direct(initial, names)
