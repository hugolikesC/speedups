"""Evaluate editable sequences of simultaneous assignments to immutable slots."""

from random import Random


def label():
    return ("Paint and crossfade raster tiles",
            "Project daily stock after counts, deliveries and sales",
            "Revise and cross-reference handbook sections",
            "Compose rigid poses in a moving assembly")


# An assignment is (destination, ordered source slots, parameters). Kernels
# read exactly those slots, always from the state before the entire stage.
def _paint(i, old, src, data):
    ink, alpha = data
    if not src:
        return ink
    top = ink if len(src) == 1 else old[src[1]]
    bottom = old[src[0]]
    beta = 256 - alpha
    return bytes((alpha * a + beta * b) >> 8 for a, b in zip(top, bottom))


def _stock(i, old, src, data):
    count, deliveries, sales = data
    opening = old[src[0]] if src else count
    rate = 2 if i % 7 >= 5 else 1
    return tuple(max(0, q + d - rate * s) for q, d, s in zip(opening, deliveries, sales))


def _section(i, old, src, data):
    if not src:
        return "Revision " + str(i + 1) + " / " + data
    text = old[src[0]]
    if len(src) == 1:
        return "\n".join(data + line.strip() for line in text.splitlines() if line.strip())
    heading = old[src[1]].partition("\n")[0]
    return text + "\n" + data + heading


def _pose(i, old, src, data):
    if not src:
        return data
    c, s, x, y = data
    a, b, u, v = old[src[0]]
    return a*c - b*s, b*c + a*s, u + a*x - b*y, v + b*x + a*y


def _kernel(kind):
    if kind == "tiles":
        return _paint
    if kind == "stock":
        return _stock
    if kind == "sections":
        return _section
    if kind == "poses":
        return _pose
    raise ValueError(kind)


def _stage(old, index, commands, compute):
    new = old.copy()
    for dst, src, data in commands:
        new[dst] = compute(index, old, src, data)
    return new


def direct(payload):
    kind, initial, edits = payload
    compute = _kernel(kind)
    program, answers = [], []
    start = list(initial)
    for at, drop, added in edits:
        program[at:at + drop] = added
        state = start
        for i, commands in enumerate(program):
            state = _stage(state, i, commands, compute)
        answers.append(tuple(state))
    return tuple(answers)


def strong(payload):
    """Restore the unchanged prefix and stop at exact suffix convergence."""
    kind, initial, edits = payload
    compute = _kernel(kind)
    program, answers = [], []
    snapshots = [list(initial)]
    for at, drop, added in edits:
        # Align previous suffix snapshots with their new stages.
        prior = snapshots[at + drop]
        program[at:at + drop] = added
        snapshots[at + 1:at + drop + 1] = [None] * len(added)
        state = snapshots[at]
        end = at + len(added)
        for i in range(at, end):
            state = _stage(state, i, program[i], compute)
            snapshots[i + 1] = state
        stable = drop == len(added) or kind in ("tiles", "poses")
        if not stable or state != prior:
            for i in range(end, len(program)):
                state = _stage(state, i, program[i], compute)
                if stable and state == snapshots[i + 1]:
                    break
                snapshots[i + 1] = state
        answers.append(tuple(snapshots[-1]))
    return tuple(answers)


def _scan(program, known, at, compute):
    full, start = known[0]
    size = len(program)
    live, end = full, size
    plan = []
    dense = True
    while live and end:
        saved = known[end]
        if saved is not None and live & saved[0] == live:
            return plan, saved[1], None
        end -= 1
        pending, inputs = live, 0
        chosen = []
        commands = program[end]
        for item in reversed(commands):
            dst, src, _ = item
            bit = 1 << dst
            if pending & bit:
                pending ^= bit
                chosen.append(item)
                for j in src:
                    inputs |= 1 << j
                if not pending:
                    break
        if chosen:
            chosen.reverse()
            # Distance from the end survives splices in an irrelevant prefix.
            plan.append((size - end, live, chosen))
        live = pending | inputs
        if live != full or len(chosen) != len(commands):
            dense = False
        if dense and size - end == 8:
            # No eliminations or reduction in demand. Fall back to replay.
            first = at if known[at] is not None and known[at][0] == full else 0
            state = known[first][1]
            for i in range(first, size):
                state = _stage(state, i, program[i], compute)
                known[i + 1] = (full, state)
            return (), state, None
    return plan, start, size - end if not live else None


def optimized(payload):
    """Reuse certified prefix snapshots and position-adjusted suffix plans."""
    kind, initial, edits = payload
    compute = _kernel(kind)
    program, answers = [], []
    start = list(initial)
    full = (1 << len(start)) - 1
    known = [(full, start)]
    span = None
    for at, drop, added in edits:
        reusable = span is not None and at + drop <= len(program) - span
        program[at:at + drop] = added
        del known[at + 1:]
        known.extend([None] * (len(program) - at))
        if reusable:
            if drop == len(added) or kind in ("tiles", "poses"):
                answers.append(answers[-1])
                continue
            state = start
        else:
            plan, state, span = _scan(program, known, at, compute)
        for offset, valid, commands in reversed(plan):
            i = len(program) - offset
            state = _stage(state, i, commands, compute)
            known[i + 1] = (valid, state)
        answers.append(tuple(state))
    return tuple(answers)


def _edits(n, build, pick):
    # A bulk load, insert, late revision, removal, replacement, duplicate
    # occurrence and a deletion. Later decisions depend only on recipe length.
    rows = [build(i) for i in range(n)]
    edits = [(0, 0, tuple(rows))]
    for k in range(6):
        if k in (1, 4):
            at = len(rows) - 2 - pick(4)
        else:
            at = pick(len(rows) - 2)
        drop = (0, 1, 2, 1, 0, 1)[k]
        if k in (2, 5):
            added = ()
        elif k == 4:
            added = (rows[at],)
        else:
            added = (build(n + k),)
        rows[at:at + drop] = added
        edits.append((at, drop, added))
    return tuple(edits)


def _tiles(pick):
    def patch():
        return bytes(pick(256) for _ in range(16))

    def layer(i):
        left = pick(8)
        commands = []
        for j in range(3):
            dst = (left + j) % 8
            mode = pick(6)
            if mode < 2:
                commands.append((dst, (), (patch(), 256)))
            elif mode == 2:
                commands.append((dst, (dst, pick(8)), (b"", 128)))
            else:
                commands.append((dst, (dst,), (patch(), 32 + pick(192))))
        return tuple(commands)

    return "tiles", tuple(patch() for _ in range(8)), _edits(60, layer, pick)


def _stores(pick):
    def counts():
        return tuple(12 + pick(40) for _ in range(8))

    offsets = tuple(pick(7) for _ in range(5))

    def day(i):
        commands = []
        for d, offset in enumerate(offsets):
            audited = (i + offset) % 7 == 0
            delivery = tuple(pick(8) for _ in range(8))
            sales = tuple(1 + pick(5) for _ in range(8))
            data = (counts() if audited else (), delivery, sales)
            commands.append((d, () if audited else (d,), data))
        return tuple(commands)

    return "stock", tuple(counts() for _ in offsets), _edits(49, day, pick)


def _sections(pick):
    topics = ("Plan", "Pack", "Travel", "Set up", "Close", "Review")
    verbs = ("Check", "Unpack", "Record", "Count", "Clean", "Load")
    nouns = ("ropes", "lamps", "tents", "signs", "mats", "chairs")

    def draft(d):
        lines = [topics[d]]
        for _ in range(6):
            lines.append("  " + verbs[pick(6)] + " the " + nouns[pick(6)] + ". ")
        return "\n".join(lines)

    def revision(i):
        d = pick(6)
        other = (d + 1 + pick(5)) % 6
        if i % 2:
            change = (d, (d, other), "See ")
        else:
            change = (d, (), draft(d))
        return change, (other, (other,), " " * (1 + pick(4)))

    return "sections", tuple(draft(j) for j in range(6)), _edits(64, revision, pick)


def _poses(pick):
    turns = ((1, 0), (0, 1), (-1, 0), (0, -1))

    def pose():
        return turns[pick(4)] + (pick(21) - 10, pick(21) - 10)

    def advance(i):
        shift = pick(4)
        return tuple((d, ((d + shift) % 4,), pose()) for d in range(4))

    return "poses", tuple(pose() for _ in range(4)), _edits(54, advance, pick)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"first": _tiles(pick), "second": _stores(pick),
            "third": _sections(pick), "adverse": _poses(pick)}
