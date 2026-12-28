"""Twelve development streams. Use a local RNG only in the input generator."""
from random import Random
from engines import Job, MODES

SEED = 1967324
PROFILES = ("repeat", "rotation", "eviction")
LENGTHS = (96, 120, 128, 80, 136, 104, 88, 128)
DEPTS = ("paper", "storage", "kitchen", "tools", "outdoor", "lighting")


def parcel(item):
    """Base charge, mass in quarter kilograms, zone and oversize fee."""
    units, zone = divmod(item % 480, 6)
    return 345 + 32*zone + 17*min(units, 20) + 11*max(0, units-20) + 210*(item % 17 == 0)


def tax(cents):
    return (109*cents+50)//100


def price(code, read):
    cents = 175 + code % 8250
    if code % 19 == 0:
        return cents
    space = DEPTS[code % len(DEPTS)]
    rate = read(space)
    if cents >= read("cut"):
        rate += read("large")
    return cents - (rate*cents+50)//100


def rounded(cents):
    return ((cents+2)//5)*5


def relevance(x):
    demand, days = divmod(x % 9001, 71)
    return 4*demand - 3*days + 9*(x % 11 == 0)


def tier(x):
    return min(18, x//23)


def refill(item, read):
    amount = item % 79
    target = read(DEPTS[item % 6])
    if amount >= target:
        return target - amount
    rate = read("fast") if item % 9 < 3 else read("slow")
    return (target-amount)*rate


def crates(x):
    return (x+11)//12


def task(mode):
    if mode == "map":
        return parcel, tax, None
    if mode == "watch":
        return price, rounded, dict(zip(DEPTS, (8, 17, 20, 12, 0, 10)), cut=3500, large=5)
    if mode == "map-top":
        return relevance, tier, None
    return refill, crates, dict(zip(DEPTS, (43, 16, 72, 49, 50, 19)), fast=11, slow=5)


def jobs():
    for index, mode in enumerate(MODES):
        score, post, base = task(mode)
        for j, profile in enumerate(PROFILES):
            rng = Random(SEED + 100*index + j)
            cap = ((192, 32, 23), (192, 0, 35), (256, 48, 1), (256, 16, 41))[index][j]
            k = ((1, 9, 53) if index == 2 else (7, 45, 3))[j] if index >= 2 else None
            population = rng.sample(range(10, 500000), 2048)
            inputs = []
            for i, n in enumerate(LENGTHS):
                if profile == "repeat":
                    items = tuple(population[rng.randrange(37)] for _ in range(n))
                elif profile == "rotation":
                    items = tuple(population[160*i:160*i+n])
                else:
                    group = max(18, cap+5)
                    items = tuple(population[(q+7*i) % group] for q in range(n))
                changes = {}
                if base is not None and i:
                    if profile == "rotation":
                        changes = {key: rng.randint(8, 27) for key in DEPTS}
                        if index == 1:
                            changes["cut"] = rng.randint(1000, 7500)
                        else:
                            changes["fast"] = rng.randint(1, 12)
                    elif i % 3:
                        changes[DEPTS[(i+j) % 6]] = rng.randint(5, 35)
                    else:
                        changes["large" if index == 1 else "slow"] = 5
                inputs.append((items, changes))
            yield Job(f"{mode}/{profile}", score, post, base, k, cap, tuple(inputs))
