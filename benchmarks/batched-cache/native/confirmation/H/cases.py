"""Synthetic weather dashboard pages and four-week rain gauge reports."""
from random import Random
from types import MappingProxyType


def temperatures(seed):
    """Raw station number and two hourly readings in tenths of a degree C."""
    rng = Random(seed)
    ambient = rng.randint(110, 270)
    trend = rng.randint(-8, 8)
    for district in range(9):
        local = ambient + rng.randint(-24, 24)
        change = trend + rng.randint(-4, 4)
        for cell in range(9):
            before = local + rng.randint(-7, 7)
            after = before + change + rng.randint(-3, 3)
            gap = rng.randrange(20)
            site = 9 * district + cell + 1
            yield site, None if gap == 0 else before, None if gap == 1 else after


def _dashboard(seed):
    records = MappingProxyType({f"T{n:02d}": (a, b) for n, a, b in temperatures(seed)})

    def evaluate(key):
        pair = records.get(key)
        if pair is None or None in pair:
            return None
        return pair[1] - pair[0]

    rng = Random(seed + 1)
    batches = []
    for _ in range(18):
        home = rng.randrange(9)
        neighbors = [d for d in range(9)
                     if abs(d // 3 - home // 3) + abs(d % 3 - home % 3) == 1]
        first = neighbors.pop(rng.randrange(len(neighbors)))
        second = rng.choice(neighbors)
        local = 9 * home + rng.randint(1, 9)
        others = [n for n in range(1, 82) if n != local]
        other = others.pop(rng.randrange(len(others)))
        pins = [local, other, rng.choice(others)]
        for district in (home, first, second, home):
            grid = list(range(9 * district + 1, 9 * district + 10))
            batches.append([f"T{n:02d}" for n in pins + grid])
    return "h-dashboard", evaluate, batches


def rainfall(seed):
    """Raw gauge number, day and 24 hourly amounts in tenths of a millimeter."""
    rng = Random(seed + 2)
    for day in range(1, 29):
        showers = [(rng.randrange(24), rng.randint(1, 5), rng.randint(3, 25))
                   for _ in range(rng.randrange(4))]
        for gauge in range(1, 25):
            amounts = [0] * 24
            for start, duration, ceiling in showers:
                if rng.randrange(5):
                    for hour in range(start, min(24, start + duration)):
                        amounts[hour] += rng.randint(1, ceiling)
            yield gauge, day, bytes(amounts)


def _reports(seed):
    records = MappingProxyType({f"G{g:02d}/D{d:02d}": h for g, d, h in rainfall(seed)})

    def evaluate(key):
        hours = records.get(key)
        if hours is None:
            return None
        rolling = peak = sum(hours[:3])
        for i in range(3, 24):
            rolling += hours[i] - hours[i - 3]
            if rolling > peak:
                peak = rolling
        return f"{sum(hours)},{24 - hours.count(0)},{peak}"

    batches = [[f"G{g:02d}/D{d:02d}" for d in range(1, 29)] for g in range(1, 25)]
    return "h-gauge-reports", evaluate, batches


def cases(seed):
    """Yield two independent snapshots in a fixed application order."""
    yield _dashboard(seed)
    yield _reports(seed)
