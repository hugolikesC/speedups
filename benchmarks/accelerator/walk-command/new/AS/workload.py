"""Forecast schedule deviations for a flatbed paper cutter."""


def generate(seed, n, m, horizon):
    """Build a library of sheet programs and a batch of resumptions."""
    state = seed % 2147483646 + 1

    def pick(count):
        # Exactly one state update, even when there is only one choice.
        nonlocal state
        state = state * 48271 % 2147483647
        return state * count // 2147483647

    nxt, cost = [], []
    launches, checkpoints = [], []

    def emit(duration):
        index = len(nxt)
        nxt.append(index + 1)
        cost.append(duration - 200000)
        return index

    while len(nxt) < n:
        remaining = n - len(nxt)
        style = pick(10)
        if style < 5:
            # Multiple small rectangles on a sticker sheet.
            commands, copies = 5, 8 + pick(41)
            width, height = 22 + pick(32), 12 + pick(28)
        elif style < 9:
            # Fold lines precede the outer cuts on card stock.
            commands, copies = 9, 2 + pick(11)
            width, height = 54 + pick(60), 30 + pick(46)
        else:
            # Detailed inserts have extra internal cuts and scores.
            commands, copies = 17, 1 + pick(5)
            width, height = 80 + pick(81), 50 + pick(61)

        setup = 3 + pick(8)
        size = min(remaining, commands * copies + 1 + setup)
        if remaining - size < 14:
            size = remaining
        setup = min(setup, size // 4)
        cutting = size - setup - 1
        speed = 2100 + pick(1701)  # microseconds per millimetre

        # IDs follow the drawing order. The cutter finishes all internal
        # details before releasing any piece from the surrounding sheet.
        details, outlines = [], []
        if cutting:
            count = max(1, cutting // commands)
            common, extra = divmod(cutting, count)
            for piece in range(count):
                length = common + (piece < extra)
                internal = max(0, length - 5)
                if internal:
                    start = len(nxt)
                    for _ in range(internal):
                        emit(18000 + speed * (3 + pick(28)))
                    details.append((start, len(nxt) - 1))
                    checkpoints.append(start)
                if length == 1:
                    # A compact trim program begins with the blade in place.
                    start = emit(14000 + width * speed)
                else:
                    start = emit(65000 + pick(80001))
                    for edge in (width, height, width, height)[:length - internal - 1]:
                        emit(14000 + edge * speed)
                outlines.append((start, len(nxt) - 1))
                checkpoints.append(start)
        feed = emit(650000 + pick(300001))
        checkpoints.append(feed)
        passes = details + outlines + [(feed, feed)]
        first = passes[0][0]
        launches.append(first)
        target = first
        for start, end in reversed(passes):
            nxt[end] = target
            target = start

        # A fresh blade or a stock change can require different test
        # strokes. Both preparations finish at the same registration scan.
        if setup:
            scan = emit(280000 + pick(170001))
            nxt[scan] = first
            launches.append(scan)
            if setup > 1:
                knife = 1 + pick(setup - 1)
                for length in (knife, setup - 1 - knife):
                    if length:
                        launches.append(len(nxt))
                        for _ in range(length):
                            emit(95000 + pick(220001))
                        nxt[-1] = scan

    queries = []
    low = horizon // 2
    for i in range(m):
        kind = pick(10)
        if kind < 4:
            start = launches[pick(len(launches))]
        elif kind < 8:
            start = checkpoints[pick(len(checkpoints))]
        else:
            start = pick(n)
        steps = horizon if i == 0 else low + pick(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Run one cutter command per requested step, charging its departure."""
    answers = []
    for start, steps in queries:
        point = start
        elapsed = 0
        for _ in range(steps):
            elapsed += cost[point]
            point = nxt[point]
        answers.append((point, elapsed))
    return tuple(answers)
