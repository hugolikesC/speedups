"""Rolling ten-minute weight summaries at a parcel packing line."""

import random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected at least one parcel and a nonnegative poll count")
    rng = random.Random(seed)
    weights, arrivals = [], []
    second = 0
    while len(weights) < n:
        if weights and rng.randrange(32) == 0:
            second += rng.randint(180, 1080)
        nominal = rng.choice((180, 350, 550, 900, 1250, 2100, 4600, 7500, 12000))
        spread = nominal // 20
        count = min(n - len(weights), rng.randint(6, 30))
        for _ in range(count):
            second += rng.randint(1, 5)
            arrivals.append(second)
            weights.append(nominal + rng.randint(-spread, spread))

    # At each poll include scans after the left time boundary through the poll.
    requests = []
    left = right = 0
    for poll in range(1, q + 1):
        now = second * poll // q
        while right < n and arrivals[right] <= now:
            right += 1
        while left < right and arrivals[left] <= now - 600:
            left += 1
        requests.append((left, right))

    # A delayed update occasionally arrives just after its successor.
    late = rng.randint(12, 28)
    while late < q:
        requests[late - 1], requests[late] = requests[late], requests[late - 1]
        late += rng.randint(20, 44)
    return tuple(weights), tuple(requests)
