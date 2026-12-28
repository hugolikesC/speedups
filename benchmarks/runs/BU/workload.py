"""Weighted runs of abstract elevator movement and stop events."""

from random import Random


STOP, UP, DOWN = 0, 1, 2


def _table(idle, brake, rise, fall, launch, reverse):
    nexts, costs = [], []
    for floor, rate in enumerate(idle):
        rest = 3 * floor
        for mode in (STOP, UP, DOWN):
            stop_cost = rate + (brake[floor] if mode else 0)
            targets, fees = [rest], [stop_cost]
            for direction, step in ((UP, 1), (DOWN, -1)):
                dest = floor + step
                if 0 <= dest < len(idle):
                    fee = rise[floor] if direction == UP else fall[dest]
                    if mode != direction:
                        fee += launch if mode == STOP else reverse
                    targets.append(3 * dest + direction)
                    fees.append(fee)
                else:
                    targets.append(rest)
                    fees.append(stop_cost)
            nexts.append(tuple(targets))
            costs.append(tuple(fees))
    return tuple(nexts), tuple(costs)


def cases(seed):
    draw = Random(seed).random
    levels = 20 + int(13 * draw())
    idle = [1 + int(5 * draw()) for _ in range(levels)]
    brake = [2 + int(7 * draw()) for _ in range(levels)]
    rise = [15 + int(15 * draw()) for _ in range(levels - 1)]
    fall = [-6 - int(13 * draw()) for _ in range(levels - 1)]
    spec = _table(idle, brake, rise, fall, 4 + int(5 * draw()), 9 + int(8 * draw()))

    requests = [(0, ()), (3 * levels - 1, ((UP, 0), (STOP, 0)))]
    for _ in range(78):
        start = int(3 * levels * draw())
        floor = start // 3
        runs = []
        for _ in range(8 + int(13 * draw())):
            # Occasionally change the destination after a short initial move.
            if draw() < 0.25:
                step = 1 if draw() < 0.5 else -1
                ticks = 1 + int(5 * draw())
                runs.append((UP if step > 0 else DOWN, ticks))
                floor = min(levels - 1, max(0, floor + step * ticks))
            # Commands can continue for up to four ticks beyond an endpoint.
            target = int((levels + 8) * draw()) - 4
            runs.append((UP if target >= floor else DOWN, abs(target - floor)))
            runs.append((STOP, 180 + int(381 * draw())))
            floor = min(levels - 1, max(0, target))
        requests.append((start, tuple(runs)))
    return {"elevator-stops": (spec, requests)}


def _routes(costs, direction):
    """Index the cost to the terminal from every state and moving landing."""
    levels = len(costs) // 3
    floors = range(levels - 1, -1, -1) if direction == UP else range(levels)
    landings = []
    routes = [None] * len(costs)
    remaining = 0
    for distance, floor in enumerate(floors):
        rest = 3 * floor
        for state in range(rest, rest + 3):
            # Only the first edge depends on the original mode.
            cost = costs[state][direction] + remaining if distance else 0
            routes[state] = (distance, cost, landings)
        moving = rest + direction
        remaining = routes[moving][1]
        landings.append((moving, remaining))
    return routes


class _Elevator:
    def __init__(self, spec):
        nexts, costs = spec
        self.routes = (None, _routes(costs, UP), _routes(costs, DOWN))
        self.stops = []
        for targets, fees in zip(nexts, costs):
            rest = targets[STOP]
            rate = costs[rest][STOP]
            self.stops.append((rest, fees[STOP] - rate, rate))

    def apply(self, request):
        state, runs = request
        routes, stops = self.routes, self.stops
        total = 0
        for symbol, count in runs:
            if not count:
                continue
            if symbol != STOP:
                distance, cost, landings = routes[symbol][state]
                if count <= distance:
                    state, remaining = landings[distance - count]
                    total += cost - remaining
                    continue
                if distance:
                    state = landings[0][0]
                    total += cost
                    count -= distance
            # STOP or an outward tail. At distance zero keep the initial
            # mode until the first stop charges its braking fee.
            state, brake, rate = stops[state]
            total += brake + rate * count
        return state, total


def special(spec):
    return _Elevator(spec)
