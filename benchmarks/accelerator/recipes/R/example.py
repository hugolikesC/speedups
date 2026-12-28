"""Check a shared workshop picking board after each complete text export."""

from random import Random


M, B, T, CANCEL_BIN, CANCEL_TOOL, PIPE, LF = b"MBTbt|\n"
BIN, TOOL, BOTH, EMPTY = 1, 2, 3, 4
_NEEDS = ((), ("bin",), ("tool",), ("bin", "tool"))
_PAIRS = (
    ("birch ply", "panel saw"), ("canvas", "sewing bench"),
    ("maple strip", "sander"), ("cord", "loom"),
    ("card stock", "cutter"), ("brass sheet", "roller"),
)


def label():
    return "Workshop bin and tool booking readiness"


def _decision(missing, unfinished):
    if missing == EMPTY:
        return 0, None, "idle"
    if unfinished > int(missing != 0):
        action = "review earlier requests"
    elif missing:
        action = "finish latest request"
    else:
        action = "release batch"
    return unfinished, _NEEDS[missing], action


def direct(payload):
    replies = []
    for document in payload:
        missing = EMPTY
        unfinished = 0
        for line in document.split(b"\n"):
            if len(line) < 2 or line[1] != PIPE:
                continue
            tag = line[0]
            if tag == M:
                if 0 < missing < EMPTY:
                    unfinished += 1
                missing = BOTH
            elif missing != EMPTY:
                if tag == B:
                    missing &= TOOL
                elif tag == T:
                    missing &= BIN
                elif tag == CANCEL_BIN:
                    missing |= BIN
                elif tag == CANCEL_TOOL:
                    missing |= TOOL
        if 0 < missing < EMPTY:
            unfinished += 1
        replies.append(_decision(missing, unfinished))
    return tuple(replies)


def _machine():
    # Each block has a line start, a body and pending one-letter commands.
    # The last block has no active request, so only M can change it.
    table, weights = [], []
    zero = (0,) * 256
    for missing in range(5):
        base = 5 * missing
        body = bytearray([base + 1]) * 256
        body[LF] = base
        start = body.copy()
        start[M] = base + 2
        commits = [(BOTH, 1)]
        if missing != EMPTY:
            for bit, assign, cancel in ((BIN, B, CANCEL_BIN), (TOOL, T, CANCEL_TOOL)):
                # Only one command can toggle this bit. Its opposite is a no-op.
                start[assign if missing & bit else cancel] = base + 2 + len(commits)
                after = missing ^ bit
                commits.append((after, int(after != 0) - int(missing != 0)))
        table.extend((bytes(start), bytes(body)))
        weights.extend((zero, zero))
        for after, delta in commits:
            pending = body.copy()
            pending[PIPE] = 5 * after + 1
            weight = [0] * 256
            weight[PIPE] = delta
            table.append(bytes(pending))
            weights.append(tuple(weight))
    return tuple(table), tuple(weights)


def integrated(engine, payload):
    table, weights = _machine()
    scan = engine.scan(table, weights, start=5 * EMPTY)
    previous = None
    replies = []
    for document in payload:
        if previous is None:
            state, unfinished = scan.apply(document)
        else:
            a, b, p, q = engine.bounds(previous, document)
            state, unfinished = scan.edit(a, b, document[p:q])
        replies.append(_decision(state // 5, unfinished))
        previous = document
    return tuple(replies)


def _ticket(rng, number):
    material, tool = rng.choice(_PAIRS)
    request = f"M|{number:03d} {rng.randrange(1, 10)} {material}".encode()
    location = f"B|{rng.choice('ABCDE')}-{rng.randrange(1, 25):02d}".encode()
    booking = f"T|{tool} day{rng.randrange(1, 8)}-{rng.randrange(1, 25):02d}".encode()
    if rng.randrange(2):
        return [request, location, booking]
    return [request, booking, location]


def _export(board, newline):
    return newline.join(line for ticket in board for line in ticket) + newline


def _move(line):
    return line[:-2] + f"{1 + int(line[-2:]) % 24:02d}".encode()


def _local(rng):
    board = [_ticket(rng, i) for i in range(rng.randrange(130, 161))]
    newline = rng.choice((b"\n", b"\r\n"))
    frames = [_export(board, newline)]
    corrections = rng.sample(board[:-1], 9)
    for turn in range(3):
        # Withdraw a recorded assignment and confirm its replacement.
        ticket = corrections[3 * turn]
        field = ticket[rng.choice((1, 2))]
        ticket.append(field[:1].lower() + field[1:])
        frames.append(_export(board, newline))
        ticket.append(_move(field))
        frames.append(_export(board, newline))

        # Replace an obsolete entry while editing the original ticket.
        ticket = corrections[3 * turn + 1]
        i = rng.choice((1, 2))
        field = ticket.pop(i)
        frames.append(_export(board, newline))
        ticket.insert(i, _move(field))
        frames.append(_export(board, newline))

        # Correct a location or slot without changing its confirmation.
        ticket = corrections[3 * turn + 2]
        i = rng.choice((1, 2))
        ticket[i] = _move(ticket[i])
        frames.append(_export(board, newline))

        fresh = _ticket(rng, len(board))
        board.append([])
        for line in fresh:
            board[-1].append(line)
            frames.append(_export(board, newline))
    return tuple(frames)


def _turnover(rng):
    frames = []
    for _ in range(22):
        board = [_ticket(rng, i) for i in range(rng.randrange(130, 161))]
        for ticket in rng.sample(board[:-1], rng.randrange(6)):
            ticket.pop(rng.choice((1, 2)))
        if rng.randrange(3) == 0:
            del board[-1][rng.choice((1, 2)):]
        frames.append(_export(board, rng.choice((b"\r\n", b"\n"))))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _local(rng), "turnover": _turnover(rng)}
