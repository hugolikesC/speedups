"""Exact combined axis travel for the stencil carriage program layout."""

from itertools import accumulate


def _program(nxt, home):
    # In a program's consecutive numbering, the first two returns to the
    # datum end the sheet and the registration path, respectively. A third
    # path, if present, returns to the final registration mark.
    stop = nxt.index(home, home) + 1
    after = stop
    if after < len(nxt):
        after = nxt.index(home, after) + 1
        if after < len(nxt):
            after = nxt.index(after - 1, after) + 1
    return [home, stop, after, None]


def solve(nxt, cost, queries):
    if not queries:
        return ()
    # A sheet contains at most 27 * 24 holes and its datum. Limit the
    # combined forward searches for sparse requests to n transitions.
    # Otherwise share a directory of contiguous program spans.
    sparse = 649 * len(queries) < len(nxt)
    directory = []
    home = after = 0
    answers = []
    append = answers.append
    for state, steps in queries:
        if steps == 0:
            append((state, 0))
            continue
        if steps <= 4:
            total = 0
            for _ in range(steps):
                total += cost[state]
                state = nxt[state]
            append((state, total))
            continue

        if not home <= state < after:
            if sparse:
                # Only run ends break the successor numbering. A restart
                # ends at the last mark, which itself points back to home.
                i = state
                goal = state + steps
                while i < goal and nxt[i] > i:
                    i += 1
                if i == goal:
                    append((goal, sum(cost[state:goal])))
                    continue
                anchor = nxt[i]
                if nxt[anchor] < anchor:
                    anchor = nxt[anchor]
                record = _program(nxt, anchor)
            else:
                while state >= len(directory):
                    start = len(directory)
                    record = _program(nxt, start)
                    directory.extend([record] * (record[2] - start))
                record = directory[state]

            home, stop, after, prefix = record
            if prefix is None:
                prefix = list(accumulate(cost[home:stop], initial=0))
                record[3] = prefix
            period = stop - home
            lap = prefix[period]

        # At most four edges precede the sheet, even from a restart.
        total = 0
        while state >= stop:
            total += cost[state]
            state = nxt[state]
            steps -= 1
        start = state - home
        turns, end = divmod(start + steps, period)
        append((home + end, total + turns * lap + prefix[end] - prefix[start]))
    return tuple(answers)
