"""Reconcile returned carts of rental chairs against the next dispatch."""

from random import Random


def compute(row):
    """Return chairs to load, shortage, spare chairs and chairs on hold."""
    present = row[1] + row[2]
    held = row[3]
    wash = row[4]
    if wash:
        finish = row[5]
        if finish < 0 or finish > row[6]:
            held += wash
    ready = present - held
    needed = row[7]
    if ready < needed:
        return ready, needed - ready, 0, held
    return needed, 0, ready - needed, held


def special(rows, requests):
    """Process the manifest in one pass with the arithmetic in the loop."""
    results = []
    for _, listed, correction, held, wash, finish, cutoff, needed in rows:
        if wash and (finish == -1 or finish > cutoff):
            held += wash
        available = listed + correction - held
        balance = available - needed
        if balance >= 0:
            results.append((needed, 0, balance, held))
        else:
            results.append((available, -balance, 0, held))
    return tuple(results)


def _manifest(pick, mixed):
    rows = []
    for _ in range(10):
        if not mixed:
            pack = (20, 24, 30, 36)[pick(4)]
            allotment = pack if pick(3) else pack - 4
            truck_cutoff = 120 + pick(241)
        for _ in range(24 + pick(17)):
            if mixed:
                # Consolidated partial returns from different events.
                listed = 12 + pick(25)
                correction = pick(6) - 3
                repair = pick(4)
                wash = pick(listed + correction - repair + 1)
                cutoff = 90 + pick(271)
                needed = 8 + pick(25)
            else:
                # A load of uniform carts, with exceptions found on intake.
                listed, cutoff, needed = pack, truck_cutoff, allotment
                correction = repair = wash = 0
                exception = pick(20)
                if exception == 0:
                    correction = (-2, -1, 1, 2)[pick(4)]
                elif exception == 1:
                    repair = 1 + pick(3)
                elif exception == 2:
                    wash = 1 + pick(listed)
            finish = cutoff - 60 + pick(121) if wash and pick(5) else -1
            rows.append((len(rows) + 1, listed, correction, repair, wash,
                         finish, cutoff, needed))
    return tuple(rows), ()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"ordinary": _manifest(pick, False), "adverse": _manifest(pick, True)}
