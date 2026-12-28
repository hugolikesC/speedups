"""Energy accounting for a conveyor with a brake and three drive speeds."""

from random import Random


def _line(positions, pick):
    height = [min(i, positions - i) for i in range(positions + 1)]
    work = [2 + pick(4) + 9 * (height[i + 1] - height[i])
            for i in range(positions)]
    nexts, costs = [], []
    for i in range(positions):
        stopped, moving = 2 * i, 2 * i + 1
        idle = 1 + pick(3)
        brake = 12 + pick(8)
        launch = 18 + pick(7)
        targets = [stopped]
        starting = [idle]
        running = [idle - brake]
        for speed in (1, 2, 3):
            targets.append(2 * ((i + speed) % positions) + 1)
            starting.append(launch + 3 * speed)
            running.append(speed * speed + sum(
                work[(i + k) % positions] for k in range(speed)))
        nexts.extend(((stopped, moving, moving, moving), tuple(targets)))
        costs.extend((tuple(starting), tuple(running)))
    return tuple(nexts), tuple(costs)


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    positions = 30 + 6 * pick(4)
    spec = _line(positions, pick)
    requests = [(0, ()), (2 * positions - 1, ((0, 0), (1, 1), (0, 1)))]
    for _ in range(70 + pick(19)):
        start = pick(2 * positions)
        runs = []
        for _ in range(10 + pick(8)):
            speed = 1 + pick(3)
            period = positions // speed
            ticks = 1 + (2 + pick(5)) * period + pick(period)
            runs.append((speed, ticks))
            if speed > 1 and pick(2):
                runs.append((1, pick(9)))  # optional low-speed adjustment
            runs.append((0, 125 + pick(150)))
        requests.append((start, tuple(runs)))
    return {"conveyor-shifts": (spec, requests)}


class _Conveyor:
    def __init__(self, spec):
        _, costs = spec
        size = len(costs)
        self.stop = tuple((s & ~1, costs[s & ~1][0],
                           costs[s][0] - costs[s & ~1][0])
                          for s in range(size))
        drives = [None]
        for speed in (1, 2, 3):
            table = [None] * size
            for base in range(speed):
                # The track length is divisible by each speed.
                cycle = tuple(range(2 * base + 1, size, 2 * speed))
                sums = [0]
                for s in cycle:
                    sums.append(sums[-1] + costs[s][speed])
                prefix = tuple(sums)
                length, lap = len(cycle), prefix[-1]
                for i, s in enumerate(cycle):
                    table[s] = (i, -prefix[i], length, lap, cycle, prefix)
                    # Starting from rest consumes one tick without advancing.
                    bias = costs[s - 1][speed] - prefix[i]
                    table[s - 1] = (i - 1, bias, length, lap, cycle, prefix)
            drives.append(tuple(table))
        self.drives = tuple(drives)

    def apply(self, request):
        state, runs = request
        stop, drives = self.stop, self.drives
        total = 0
        for speed, count in runs:
            if not count:
                continue
            if not speed:
                state, idle, adjustment = stop[state]
                total += count * idle + adjustment
            else:
                offset, bias, length, lap, cycle, prefix = drives[speed][state]
                laps, end = divmod(count + offset, length)
                total += laps * lap + prefix[end] + bias
                state = cycle[end]
        return state, total


def special(spec):
    return _Conveyor(spec)
