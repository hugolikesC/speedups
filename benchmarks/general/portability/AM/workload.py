"""Plan whole sheets for die-cutting orders within individual press windows."""

from random import Random


_QUEUED = 0
_RELEASED = 1
_RUNNING = 2
_HELD = 3
_IDLE = (0, 0, 0, 0)


def compute(row):
    state = row[0]
    if state == _QUEUED or state == _HELD:
        return _IDLE
    remaining = row[1] - row[2]
    stock = row[3]
    if remaining <= 0 or stock == 0:
        return _IDLE
    pieces = row[4]
    cycle = row[5]
    setup = row[6] if state == _RELEASED else 0
    available = row[7] - setup
    if available < cycle:
        return _IDLE
    sheets = min(stock, available // cycle, (remaining + pieces - 1) // pieces)
    produced = sheets * pieces
    credited = min(remaining, produced)
    return sheets, credited, produced - credited, setup + cycle * sheets


def special(rows, requests):
    """Start with idle plans and fill in only productive orders."""
    plans = [_IDLE] * len(rows)
    for i, r in enumerate(rows):
        state = r[0]
        if state == _QUEUED or state == _HELD:
            continue
        need = r[1] - r[2]
        stock = r[3]
        if need <= 0 or not stock:
            continue
        setup = r[6] if state == _RELEASED else 0
        cycle = r[5]
        sheets = (r[7] - setup) // cycle
        if sheets <= 0:
            continue
        if sheets > stock:
            sheets = stock
        pieces = r[4]
        produced = sheets * pieces
        if produced > need:
            sheets = (need - 1) // pieces + 1
            plans[i] = sheets, need, sheets * pieces - need, setup + sheets * cycle
        else:
            plans[i] = sheets, produced, 0, setup + sheets * cycle
    return tuple(plans)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    board = []
    proposals = []
    for press in range(1, 25):
        current = pick(18)
        for slot in range(18):
            order = 100000 + len(board)
            due_days = pick(21)
            target = 50 + pick(4951)
            pieces = 1 + pick(12)
            cycle = 6 + pick(40)
            setup = 60 * (5 + pick(36))
            if slot == current:
                state = _RUNNING if pick(2) else _RELEASED
            else:
                state = _QUEUED if pick(8) else _HELD
            done = pick(target) if state == _RUNNING or pick(5) == 0 else 0
            stock = 0 if pick(20) == 0 else 1 + pick(900)
            window = 60 * (30 + pick(331))
            assigned = window if slot == current else 0
            board.append((state, target, done, stock, pieces, cycle, setup,
                          assigned, order, press, due_days))
            # What would fit if this order alone received the proposed window?
            mode = _RUNNING if state == _RUNNING else _RELEASED
            proposals.append((mode, target, done, stock, pieces, cycle, setup,
                              window, order, press, due_days))
    return {"ordinary": (tuple(board), ()), "adverse": (tuple(proposals), ())}
