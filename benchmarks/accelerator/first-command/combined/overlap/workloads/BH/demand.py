"""Shift handover in a workshop making wooden tile games.

Each group of six consecutive identifiers belongs to one lot. In order,
they request tile counts, pips, packing progress, labels, inspection time
and boards for racks. Cutting and purchasing both ask for tile counts.
Packing and inspection both ask for line progress. A second cutting lot
can have the same checks with different order quantities.

The queue mixes reports for two priority lots with routine orders. A
supervisor sometimes confirms a single figure from an earlier report
while the lot snapshot is unchanged. All requests start in this packet.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    lots = rng.sample(range(21), rng.randint(12, 21))
    cutting, packing, reserve = lots[:3]
    cut, buy, pack, inspect = (0, 1), (5, 0), (2, 3), (4, 2)

    # The first five reports cover every desk in varying arrival order.
    handover = [(cutting, cut), (cutting, buy), (packing, pack),
                (packing, inspect), (reserve, cut)]
    rng.shuffle(handover)
    jobs = [6 * lot + op for lot, checks in handover for op in checks]

    priority = rng.randint(10, 55)
    reports = (cut, buy, pack, inspect, (1,), (5,), (3,), (4,))
    while len(jobs) < count:
        if rng.randrange(6) == 0:
            delay = rng.randint(4, min(len(jobs), 24))
            jobs.append(jobs[-delay])
            continue
        checks = rng.choice(reports)
        if rng.randrange(100) < priority:
            lot = cutting if checks[0] in (0, 1, 5) else packing
        else:
            lot = rng.choice(lots)
        jobs.extend(6 * lot + op for op in checks)
    return tuple(jobs[:count])
