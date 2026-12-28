"""Batch boundaries for repeated packing, grid movement and dispatch."""

from bisect import bisect_right
from itertools import accumulate


def _cartons(capacity, load, lots):
    result = []
    seals = 0
    for copies, items in lots:
        if copies and items:
            weight = sum(items)
            end = weight * copies
            if load + end <= capacity:
                load += end
                result.append((load, seals))
                continue
            prefix = list(accumulate(items, initial=0))
            # Coordinates are cumulative item weights. The incoming carton
            # begins before coordinate zero by exactly its current load.
            start = -load
            seen = {}
            while start + capacity < end:
                limit = start + capacity
                residue = limit % weight
                phase = prefix[bisect_right(prefix, residue) - 1]
                start = limit - residue + phase
                seals += 1
                prior = seen.get(phase)
                if prior is None:
                    seen[phase] = start, seals
                else:
                    old, count = prior
                    stride = start - old
                    # A carton must start strictly before the end of the tape.
                    loops = (end - 1 - start) // stride
                    start += loops * stride
                    seals += loops * (seals - count)
            load = end - start
        result.append((load, seals))
    return tuple(result)


def _workers(size, cursor, batches):
    result = []
    reroutes = 0
    for copies, masks in batches:
        if copies and masks:
            # A nonempty mask cannot select a worker above its top set bit.
            # Collapse a possible unused tail to a single always-missing slot.
            bound = size
            if size > 1024:
                bound = min(size, 1 + max(m.bit_length() for m in masks))
                cursor = min(cursor, bound - 1)
            visits = [None] * bound
            history = []
            for i in range(copies):
                prev = visits[cursor]
                if prev is not None:
                    loops, tail = divmod(copies - i, i - prev)
                    base = history[prev][1]
                    cursor, subtotal = history[prev + tail]
                    reroutes += loops * (reroutes - base) + subtotal - base
                    break
                visits[cursor] = i
                history.append((cursor, reroutes))
                for mask in masks:
                    if mask & (1 << cursor):
                        cursor += 1
                    else:
                        choices = mask & (-1 << cursor) or mask
                        # bit_length already points one past the chosen bit.
                        cursor = (choices & -choices).bit_length()
                        reroutes += 1
                    if cursor == size:
                        cursor = 0
        result.append((cursor, reroutes))
    return tuple(result)


def _runs(word):
    # Positive entries represent straight stretches, -1 and -2 are turns.
    program = []
    advance = turns = 0
    for action in word:
        if action == 76 or action == 82:
            if advance:
                program.append(advance)
                advance = 0
            if action == 76:
                program.append(-1)
                turns += 1
            else:
                program.append(-2)
                turns -= 1
        else:
            advance += 1
    if advance:
        program.append(advance)
    return program, turns


def _grid(side, pose, batches):
    # In the robot frame u points forwards and v points left.
    edge = side - 1
    directions = ((1, 0), (0, 1), (-1, 0), (0, -1))
    u, v, dx, dy = pose
    heading = directions.index((dx, dy))
    for _ in range(heading):
        u, v = v, edge - u
    hits = 0
    result = []
    for copies, word in batches:
        if not copies or not word:
            result.append((pose, hits))
            continue
        program, turns = _runs(word)
        if len(program) == 1 and program[0] > 0:
            # Repeated straight words form one run even on a very large grid.
            program[0] *= copies
            copies = 1
        # Fuse two short perpendicular stretches with cancelling turns.
        paired = (len(program) == 4 and not turns
                  and 0 < program[0] <= edge and 0 < program[2] <= edge)
        if paired:
            a, rotation, b, _ = program
            if rotation == -2:
                v = edge - v
        before = hits
        seen = {}
        path = []
        for i in range(copies):
            key = u * side + v
            prev = seen.get(key)
            if prev is not None:
                loops, tail = divmod(copies - i, i - prev)
                base = path[prev][2]
                u, v, subtotal = path[prev + tail]
                hits += loops * (hits - base) + subtotal - base
                break
            seen[key] = i
            path.append((u, v, hits))
            if paired:
                u += a
                if u > edge:
                    u -= edge
                    v = edge - v
                    hits += 1
                v += b
                if v > edge:
                    v -= edge
                    u = edge - u
                    hits += 1
            else:
                for op in program:
                    if op == -1:
                        u, v = v, edge - u
                    elif op == -2:
                        u, v = edge - v, u
                    else:
                        u += op
                        if u > edge:
                            count, rem = divmod(u - 1, edge)
                            u = rem + 1
                            hits += count
                            if count & 1:
                                v = edge - v
        if paired and rotation == -2:
            v = edge - v
        heading = (heading + copies * turns + 2 * (hits - before)) % 4
        x, y = u, v
        for _ in range(heading):
            x, y = edge - y, x
        dx, dy = directions[heading]
        pose = x, y, dx, dy
        result.append((pose, hits))
    return tuple(result)


def competitor(payload):
    kind, config, state, batches = payload
    if kind == "pack":
        return _cartons(config, state, batches)
    if kind == "route":
        return _workers(config, state, batches)
    if kind == "patrol":
        return _grid(config, state, batches)
    raise ValueError(kind)
