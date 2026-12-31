"""Compare walking distances under rotating staff garage assignments."""


def generate(seed, n, m, horizon):
    mask = (1 << 64) - 1
    state = (seed + 1442695040888963407) & mask

    def pick(count):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & mask
        return (state * count) >> 64

    nxt = [0] * n
    cost = [0] * n
    regular = []
    induction = []
    bay = 0
    while bay < n:
        decks = 1 + pick(5)
        aisles = 2 + pick(4)
        depth = 14 + pick(16)
        plugs = 2 + pick(5)
        entrance = 25 + pick(56)
        stair = 115 + pick(41)
        standard, charging, passes = [], [], []

        for level in range(decks):
            if bay == n:
                break
            for aisle in range(aisles):
                if bay == n:
                    break
                # Facing pairs of bays run from the crosswalk to the back.
                end = min(n, bay + 2*depth)
                temporary = aisle == aisles-1 and (level == 0 or pick(3) == 0)
                if temporary:
                    first = bay
                for pos in range(end-bay):
                    distance = entrance + level*stair + aisle*160 + (pos//2)*25
                    cost[bay] = 2 * (distance - 650)
                    if not temporary:
                        pool = charging if aisle == 0 and pos < plugs else standard
                        pool.append((distance, bay))
                        regular.append(bay)
                    bay += 1
                if temporary:
                    while first < end:
                        after = min(end, first + 2 + pick(9))
                        passes.append((first, after))
                        induction.append(first)
                        first = after

        # Alternate shortest and longest remaining walks within each pool.
        for pool in (standard, charging):
            pool.sort()
            left, right = 0, len(pool)-1
            while left < right:
                near, far = pool[left][1], pool[right][1]
                nxt[near] = far
                next_near = left + 1 if left + 1 < right else 0
                nxt[far] = pool[next_near][1]
                left += 1
                right -= 1
            if left == right:
                nxt[pool[left][1]] = pool[0][1]

        # Temporary rows occur after a full first aisle with standard bays.
        # A pass finishes by joining the nearer half of the regular roster.
        for first, after in passes:
            for slot in range(first, after-1):
                nxt[slot] = slot+1
            nxt[after-1] = standard[pick((len(standard)+1)//2)][1]

    starts = []
    for _ in range(m):
        kind = pick(10)
        if kind < 2 and induction:
            starts.append(induction[pick(len(induction))])
        elif kind < 9:
            starts.append(regular[pick(len(regular))])
        else:
            starts.append(pick(n))

    # Full attendance and partial schedules skewed towards longer service.
    lower = horizon // 2
    count = horizon - lower + 1
    requests = []
    for i, start in enumerate(starts):
        shifts = horizon if i == 0 or pick(5) == 0 else lower + max(pick(count), pick(count))
        requests.append((start, shifts))
    return tuple(nxt), tuple(cost), tuple(requests)


def direct(nxt, cost, queries):
    records = []
    for bay, shifts in queries:
        extra = 0
        for _ in range(shifts):
            extra += cost[bay]
            bay = nxt[bay]
        records.append((bay, extra))
    return tuple(records)
