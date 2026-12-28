"""Synthetic thermostat schedules and an exact evaluator for clipped shifts."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(size):
        return int(rng.random() * size)

    top = 80
    target = 32 + draw(13)
    radius = 2 + draw(3)
    boost = 3 + draw(3)
    shifts = (0, -1, 1, -2, 2, -boost, boost)
    power = (1, 0, 0, 4, 5, 2 * boost + 1, 2 * boost + 2)
    nexts, costs = [], []
    for s in range(top + 1):
        nexts.append(tuple(min(top, max(0, s + d)) for d in shifts))
        discomfort = max(0, abs(s - target) - radius) ** 2
        costs.append(tuple(discomfort + p for p in power))

    requests = []
    for i in range(80):
        start = (0, top)[i] if i < 2 else draw(top + 1)
        runs = []
        for j in range(10 + draw(11)):
            period = 144 + draw(217)
            warming = draw(2)
            drift = 1 + draw(100)
            drive = 0 if i == j == 0 else draw(41)
            # Passive drift, opposing normal or boost drive, then hold.
            motor = 3 + (1 - warming) + 2 * draw(2)
            runs.extend(((1 + warming, drift), (motor, drive),
                         (0, period - drift - drive)))
        requests.append((start, tuple(runs)))
    return {"thermostat-cycles": ((tuple(nexts), tuple(costs)), requests)}


def special(spec):
    return _Thermostat(spec)


class _Thermostat:
    def __init__(self, spec):
        nexts, self.costs = spec
        top = len(nexts) - 1
        plans = []
        for b, at_zero in enumerate(nexts[0]):
            # The endpoint opposite the direction of travel reveals the shift.
            shift = at_zero or nexts[top][b] - top
            if not shift:
                plans.append(None)
                continue
            if shift > 0:
                stop, order = top, range(top - 1, -1, -1)
            else:
                stop, order = 0, range(1, top + 1)
            rate = self.costs[stop][b]
            extra = [0] * (top + 1)
            hops = [0] * (top + 1)
            for s in order:
                t = nexts[s][b]
                hops[s] = hops[t] + 1
                extra[s] = self.costs[s][b] - rate + extra[t]
            plans.append((shift, stop, rate, tuple(hops), tuple(extra)))
        self.plans = tuple(plans)

    def apply(self, request):
        state, runs = request
        plans, costs = self.plans, self.costs
        total = 0
        for b, count in runs:
            plan = plans[b]
            if plan is None:
                total += count * costs[state][b]
                continue
            shift, stop, rate, hops, extra = plan
            # The excess over the saturated rate telescopes along the run.
            if count >= hops[state]:
                total += count * rate + extra[state]
                state = stop
            else:
                end = state + count * shift
                total += count * rate + extra[state] - extra[end]
                state = end
        return state, total
