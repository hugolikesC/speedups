"""Forecast combined axis travel for a stencil punching carriage."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid route size, request count or horizon")
    mask = (1 << 64) - 1
    stream = seed & mask

    def draw(limit):
        # Each draw advances once, irrespective of the requested interval.
        nonlocal stream
        stream = (6364136223846793005 * stream + 1442695040888963407) & mask
        return (stream * limit) >> 64

    nxt = []
    cost = []
    programs = []
    while len(nxt) < n:
        base = len(nxt)
        room = n - base
        columns = 5 + draw(23)
        rows = 4 + draw(21)
        marks = min(3 + draw(2), room // 4)
        restart = min(1 + draw(3), room // 8)
        holes = min(columns * rows, room - 1 - marks - restart)
        columns = min(columns, max(1, holes))

        # Coordinates are hundredths of a millimetre from the sheet datum.
        left, top = 600 + 50 * draw(21), 600 + 50 * draw(21)
        pitch_x, pitch_y = 250 + 25 * draw(31), 250 + 25 * draw(31)
        right = left + (columns - 1) * pitch_x
        bottom = top + max(0, (holes - 1) // columns) * pitch_y
        stops = [(0, 0)]
        for i in range(holes):
            row, column = divmod(i, columns)
            if row & 1:
                column = columns - 1 - column
            stops.append((left + column * pitch_x, top + row * pitch_y))

        # The two approach paths share a final registration mark. On
        # repeat sheets the carriage goes straight back to the datum.
        corners = (
            (left - 200, top - 200), (right + 200, top - 200),
            (right + 200, bottom + 200), (left - 200, bottom + 200),
        )
        stops.extend(corners[:marks])
        last_mark = holes + marks
        service = ((0, bottom + 400), (0, top), (left - 400, top))
        stops.extend(service[:restart])
        for i, (x, y) in enumerate(stops):
            if i == holes or i == last_mark:
                dest = 0
            elif i == len(stops) - 1:
                dest = last_mark
            else:
                dest = i + 1
            u, v = stops[dest]
            nxt.append(base + dest)
            cost.append(abs(u - x) + abs(v - y))

        align = base + holes + 1 if marks else base
        resume = base + last_mark + 1 if restart else align
        programs.append((base, len(stops), align, resume))

    # Operators usually ask several questions about the same program.
    # A change in horizon scales the move counts without changing the starts.
    queries = []
    low = horizon // 2
    span = horizon - low + 1
    for i in range(m):
        if i == 0 or draw(4) == 0:
            home, size, align, resume = programs[draw(len(programs))]
        mode = draw(10)
        if mode < 2:
            start = home
        elif mode == 2:
            start = align
        elif mode == 3:
            start = resume
        else:
            start = home + draw(size)
        steps = horizon if i == 0 else low + draw(span)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for state, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        append((state, total))
    return tuple(answers)
