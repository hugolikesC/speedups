"""Production deviations and review windows on one factory line."""

from random import Random


_SHIFT = 96  # Five-minute readings in an eight-hour shift.


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("expected n >= 1 and q >= 0")
    rng = Random(seed)
    values = []
    boundaries = []
    backlog = 0
    restart = -1
    for slot in range(n):
        new_shift = slot % _SHIFT == 0
        if new_shift:
            plan = rng.randrange(80, 151)
            bias = rng.randrange(-3, 4)
        if new_shift or slot == restart:
            boundaries.append(slot)
        if slot > restart and rng.randrange(72) == 0:
            restart = slot + rng.randrange(1, 6)
        if slot < restart:
            delta = -plan
        else:
            extra = min(backlog, plan // 8)
            delta = bias + rng.randrange(-4, 5) + extra
        backlog = max(0, backlog - delta)
        values.append(delta)
    boundaries.append(n)

    requests = []
    for _ in range(q):
        mode = rng.randrange(4)
        if mode < 2:
            slot = rng.randrange(n)
            start = slot - slot % _SHIFT
            if mode == 0:
                left, right = start, slot + 1
            else:
                left, right = slot, min(start + _SHIFT, n)
        elif mode == 2:
            left, right = rng.choice(boundaries), rng.choice(boundaries)
        else:
            left, right = rng.randrange(n + 1), rng.randrange(n + 1)
        requests.append((left, right) if left <= right else (right, left))
    return tuple(values), tuple(requests)
