"""Whole-litre pulses from a three-zone irrigation meter."""

from random import Random


def _meter(zones):
    # Each valve contributes its flow in litres/minute when its bit is set.
    rates = tuple(sum(flow for i, flow in enumerate(zones) if mask & (1 << i))
                  for mask in range(8))
    nexts = tuple(tuple((s + rate) % 60 for rate in rates) for s in range(60))
    costs = tuple(tuple((s + rate) // 60 for rate in rates) for s in range(60))
    return nexts, costs


def cases(seed):
    draw = Random(seed).random

    def between(lo, hi):
        return lo + int(draw() * (hi - lo + 1))

    spec = _meter((between(7, 17), between(19, 31), between(37, 58)))
    requests = []
    for i in range(between(72, 96)):
        # First window starts at valve opening with an empty meter.
        start = between(1, 59) if i else 0
        delay = between(0, 240) if i else 0
        runs = [(0, delay)]
        remaining = between(30, 150) * 60 - delay
        while remaining:
            mask = between(1, 7)
            watering = min(remaining, between(90, 360))
            runs.append((mask, watering))
            remaining -= watering
            if remaining:
                soak = min(remaining, between(240, 1200))
                runs.append((0, soak))
                remaining -= soak
        requests.append((start, tuple(runs)))
    return {"irrigation-meter": (spec, requests)}


class _Meter:
    __slots__ = ("rates",)

    def __init__(self, spec):
        nexts, costs = spec
        self.rates = tuple(60 * pulses + residue
                           for pulses, residue in zip(costs[0], nexts[0]))

    def apply(self, request):
        volume, runs = request
        rates = self.rates
        for mask, seconds in runs:
            volume += rates[mask] * seconds
        pulses, residue = divmod(volume, 60)
        return residue, pulses


def special(spec):
    return _Meter(spec)
