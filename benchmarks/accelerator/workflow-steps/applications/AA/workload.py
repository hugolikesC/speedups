"""Track the marker and schedule error of a conveyor inspection puck."""


def generate(seed, n, m, horizon):
    """Build fixed inspection circuits, then choose independent replay lengths."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(stop):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * stop) >> 64

    # Markers are numbered consecutively along each piece of belt.
    nxt = list(range(1, n + 1))
    cost = []
    launches = []
    cameras = []
    base = 0
    while base < n:
        end = min(n, base + 36 + draw(91))
        if n - end < 10:
            end = n
        size = end - base
        feed = max(3, size // 4 + draw(size // 6 + 1)) if size >= 10 else 0
        loop_end = end - feed
        nxt[loop_end - 1] = base

        # Each line has a characteristic speed and fixed local variation.
        # Positive cost means late relative to one second per marker.
        running_ms = 915 + draw(101)
        for _ in range(size):
            travel_ms = running_ms + draw(81) - 40
            cost.append(travel_ms - 1000)
        camera = base + draw(loop_end - base)
        cameras.append(camera)
        cost[camera] += 220 + draw(181)

        if feed:
            # The loop is followed in the register by the common feeder,
            # then the two launch arms. Each arm enters the same feeder.
            arm_a = loop_end + 1 + draw(feed // 3)
            arm_b = arm_a + 1 + draw(end - arm_a - 1)
            nxt[arm_a - 1] = base + draw(loop_end - base)
            nxt[arm_b - 1] = loop_end
            nxt[end - 1] = loop_end
            launches.extend((arm_a, arm_b))
            for transfer in (arm_a - 1, arm_b - 1, end - 1):
                cost[transfer] += 90 + draw(121)
        else:
            launches.append(base)
        base = end

    # Some records begin at dispatch or at the camera. Others resume a
    # trace at an arbitrary marker. Horizon never enters these choices.
    starts = []
    for _ in range(m):
        kind = draw(10)
        if kind < 3:
            starts.append(launches[draw(len(launches))])
        elif kind < 5:
            starts.append(cameras[draw(len(cameras))])
        else:
            starts.append(draw(n))

    low = horizon // 2
    queries = tuple((start, horizon if i == 0 else low + draw(horizon - low + 1))
                    for i, start in enumerate(starts))
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    answers = []
    for marker, steps in queries:
        error_ms = 0
        for _ in range(steps):
            error_ms += cost[marker]
            marker = nxt[marker]
        answers.append((marker, error_ms))
    return tuple(answers)
