"""Weighted walks meeting at shared tails and cycle entrances."""


def _orbit(nxt, cost, start, steps):
    # Store the cost BEFORE each distinct state. Once a state repeats,
    # the difference between prefix totals is the exact cost of a lap.
    index = {}
    path = []
    sums = [0]
    x = start
    while len(path) < steps and x not in index:
        index[x] = len(path)
        path.append(x)
        sums.append(sums[-1] + cost[x])
        x = nxt[x]
    if len(path) == steps:
        return x, sums[-1]
    begin = index[x]
    laps, extra = divmod(steps - begin, len(path) - begin)
    return path[begin + extra], sums[begin + extra] + laps * (sums[-1] - sums[begin])


def _reference(label, nxt, cost, jobs):
    nxt, cost, jobs = tuple(nxt), tuple(cost), tuple(jobs)
    return label, nxt, cost, jobs, tuple(_orbit(nxt, cost, s, t) for s, t in jobs)


def _junction():
    # The two arrivals at state 2 have paid 11. State 4 costs a million
    # to leave, and the first cycle state costs the opposite amount.
    h = 10**15
    return _reference(
        "junction-toll",
        (2, 3, 4, 2, 5, 6, 7, 5),
        (11, -7, 13, 18, 1000000, -1000000, 4, 7),
        ((0, 0), (0, 1), (1, 1), (1, 2), (0, 2), (1, 3),
         (0, 3), (1, 4), (0, 4), (1, 5), (0, 6), (1, 7),
         (5, 0), (6, 1), (0, h-1), (1, h), (0, 2)))


def _fan():
    # Eleven paths of different lengths converge two steps before a sink.
    nxt = [0, 0, 1]
    cost = [-1000000, 811, 997]
    jobs = []
    for length in range(1, 12):
        parent = 2
        for j in range(length):
            nxt.append(parent)
            cost.append(1000000 if j % 2 == 0 else -999999)
            parent = len(nxt) - 1
        for t in (length-1, length, length+2, length+3, 10**15):
            jobs.append((parent, t))
    return _reference("fan-to-sink", nxt, cost, jobs)


def _trunk():
    # Add branches near the cycle first. Later starts enter the middle
    # of an increasingly long shared suffix. State i costs 7*i - 15000.
    length = 5003
    ring = (6, -15, 16, 0, -4)
    arms = length + len(ring)
    nxt = list(range(1, arms)) + [length]
    cost = [7*i - 15000 for i in range(length)] + list(ring)
    jobs = []
    previous = 0
    for depth in (13, 32, 63, 127, 256, 513, 1023, 2048, 4097, 5002):
        branch = len(nxt)
        nxt.append(length - depth)
        cost.append(-depth * 31)
        for t in (10**15, 1, depth - previous + 1, depth, depth+1, depth+2):
            jobs.append((branch, t))
        previous = depth
    jobs.extend(((0, 10**15), (0, length), (branch, 0), (branch, 10**15)))

    def formula(x, t):
        total = 0
        if x >= arms:
            if not t:
                return x, 0
            total = cost[x]
            x = nxt[x]
            t -= 1
        # Sum the arithmetic progression, then the complete and partial laps.
        k = min(t, length - x)
        total += k * (14*x + 7*(k-1) - 30000) // 2
        if x+k < length:
            return x+k, total
        laps, extra = divmod(t-k, len(ring))
        return length + extra, total + laps * sum(ring) + sum(ring[:extra])

    answers = tuple(formula(s, t) for s, t in jobs)
    return "staged-trunk", tuple(nxt), tuple(cost), tuple(jobs), answers


def _balanced():
    # Paths from 5, 7 and 9 reach state 2 with identical totals, unlike
    # the path from 6. The following lap sums to zero but its prefixes vary.
    jobs = []
    for t in (0, 1, 2, 3, 4, 5, 17, 10**15-3):
        jobs.extend(((5, t+2), (7, t+3), (9, t+2), (6, t+2)))
    return _reference(
        "balanced-lap",
        (1, 2, 3, 0, 2, 4, 4, 6, 2, 8),
        (1000000, -4, -999996, 0, -11, 22, -22, 44, 0, 11),
        jobs)


def _gates():
    # Siblings have equal distances but different costs. Each sibling
    # pair reaches a different phase of the same positive-cost cycle.
    nxt = list(range(1, 11)) + [0]
    cost = [1000000 - 1000*i for i in range(11)]
    jobs = []
    for entry in (10, 3, 0, 8, 1):
        gate = len(nxt)
        a, b = gate + 1, gate + 2
        nxt.extend((entry, gate, gate))
        cost.extend((entry - 5, 71, -31))
        for t in (1, 2, 12, 13, 14, 10**15):
            jobs.extend(((a, t), (b, t)))
    return _reference("phase-gates", nxt, cost, jobs)


def _twins():
    # Two disjoint binary trees interleave their numeric addresses.
    # Their internal costs match but their two-state cycles have opposite signs.
    nxt, cost, jobs = [], [], []
    for node in range(512):
        parent = 1 if node == 0 else 0 if node == 1 else node // 2
        for lane in (0, 1):
            nxt.append(2*parent + lane)
            if node < 2:
                cost.append((1000000, -2)[node] * (1 - 2*lane))
            else:
                cost.append(-3 if node % 2 else 5)
    for node in (511, 510, 256, 19, 18, 5, 4, 2):
        distance = node.bit_length() - 1
        for t in (distance-1, distance, distance+1, 10**15):
            jobs.extend(((2*node, t), (2*node+1, t)))
    return _reference("interleaved-trees", nxt, cost, jobs)


def _short():
    # A direct walk needs eight steps total. A separate 5992-state
    # rotation is irrelevant to the five queries.
    u = 5992
    nxt = tuple(range(1, u)) + (0, u+3, u+3, u+3, u+4, u+5, u+6, u+7, u+3)
    cost = (29,) * u + (9, -5, 6, 91, -101, 7, -3, 1)
    jobs = ((u, 1), (u+1, 2), (u+2, 3), (u+4, 0), (u+1, 2))
    answers = ((u+3, 9), (u+4, 86), (u+5, -4), (u+4, 0), (u+4, 86))
    return "eight-steps", nxt, cost, jobs, answers


def _strided():
    # A stride of 37 visits all 1024 ring states. Test stopping one step
    # short of a full lap, exactly on the boundary and one step past it.
    p = 1024
    nxt = [(i+37) % p for i in range(p)]
    nxt.extend((p-1, p, p, p+1, p+2, p+3))
    cost = [5*i - 2300 for i in range(p)] + [55, 4, -4, -55, 17, 91]
    jobs = []
    for start, depth in enumerate((1, 2, 2, 3, 3, 4), p):
        far = depth + ((10**15 - depth - 1) // p) * p
        for t in (depth-1, depth, depth+1, depth+p-1, depth+p, depth+p+1,
                  far-1, far, far+1, 10**15):
            jobs.append((start, t))
    return _reference("strided-ring", nxt, cost, jobs)


def cases():
    return (_junction(), _fan(), _trunk(), _balanced(),
            _gates(), _twins(), _short(), _strided())
