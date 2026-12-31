"""Elapsed milliseconds and next ticket for independent press replays."""


def _trace(start, nxt, cost, index, lookup):
    # Temporary integers mark positions in this walk. A previous completed
    # walk instead leaves a tuple describing how to reach its rotation.
    path = []
    ticket = start
    entry = lookup(ticket)
    while entry is None:
        index[ticket] = len(path)
        path.append(ticket)
        ticket = nxt[ticket]
        entry = lookup(ticket)

    if type(entry) is int:
        # Store (ticket, elapsed before departure) for one turn, plus
        # the repeated ticket with the full turn's elapsed time.
        ring = []
        elapsed = 0
        for i in range(entry, len(path)):
            job = path[i]
            index[job] = (0, i - entry, -elapsed, ring, None)
            ring.append((job, elapsed))
            elapsed += cost[job]
        ring.append((ticket, elapsed))
        del path[entry:]
        depth = phase = bias = 0
        parent = None
    else:
        depth, phase, bias, ring, parent = entry

    # Backlogs and interrupted bundles share the saved suffix. Keep one
    # list for the newly discovered part, even when many starts use it.
    if path:
        block = (depth + len(path), path, parent)
        for job in reversed(path):
            depth += 1
            phase -= 1
            bias += cost[job]
            index[job] = (depth, phase, bias, ring, block)
    return index[start]


def solve(nxt, cost, queries):
    answers = []
    index = None
    for start, count in queries:
        if count <= 1:
            answers.append((start, 0) if count == 0 else (nxt[start], cost[start]))
            continue
        if index is None:
            # At most 24 + 64 + 144 tickets on a press. A few starts
            # need not allocate a slot for every ticket in the print room.
            if len(queries) * (24 + 64 + 144) < len(nxt):
                index = {}
                lookup = index.get
            else:
                index = [None] * len(nxt)
                lookup = index.__getitem__

        record = lookup(start)
        if record is None:
            record = _trace(start, nxt, cost, index, lookup)
        depth, phase, bias, ring, block = record
        if count >= depth:
            turns, rank = divmod(count + phase, len(ring) - 1)
            end, prefix = ring[rank]
            answers.append((end, bias + turns * ring[-1][1] + prefix))
        else:
            # The target is still in the backlog. Skip whole blocks by
            # distance to the rotation, then subtract the shared suffix.
            wanted = depth - count
            while True:
                highest, jobs, block = block
                offset = highest - wanted
                if offset < len(jobs):
                    end = jobs[offset]
                    answers.append((end, bias - index[end][2]))
                    break
    return tuple(answers)
