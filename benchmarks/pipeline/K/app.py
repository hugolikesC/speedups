"""Finite-capacity plan for a signage workshop with reserved machine queues."""
from json import JSONEncoder
from operator import add
from random import Random


_JOBS = 48
_SHIFT = 480
_DRY = (6, 10, 14)  # minutes for matte, gloss and clear stock
_MACHINES = ("printer-1", "printer-2", "printer-3", "roller-1", "roller-2",
             "bench-1", "bench-2", "bench-3")


def _routes():
    # Eight opening times, three initially loaded stocks, then four fields
    # per order. Printers and rollers rotate. Benches take pairs of orders.
    return tuple((11 + 4 * i, i % 3, 3 + i % 2, 5 + (i // 2) % 3)
                 for i in range(_JOBS))


def _sheets(qty):
    return (qty + 2) // 3


def _printing(sheets, stock, previous):
    return 3 + sheets + (5 if stock != previous else 0)


def _dry_at(printed, stock):
    return printed + _DRY[stock]


def _rolling(sheets):
    return 2 + 2 * ((sheets + 2) // 3)


def _packing(sheets, qty):
    return 2 + sheets + (qty + 9) // 10


def _late(finish, due):
    return max(0, finish - due)


def _overrun(finish):
    return max(0, finish - _SHIFT)


def _late_count(*minutes):
    return sum(1 for delay in minutes if delay)


def _total(*minutes):
    return sum(minutes)


def _plan(initial):
    nodes, targets, names, delays = [], [], [], []

    def node(fn, *parents):
        nodes.append((fn, parents))
        return len(initial) + len(nodes) - 1

    free = list(range(8))
    loaded = [8, 9, 10]
    for order, (base, press, roller, bench) in enumerate(_routes(), 1):
        qty, stock, release, due = range(base, base + 4)
        sheets = node(_sheets, qty)
        setup_run = node(_printing, sheets, stock, loaded[press])
        start = node(max, release, free[press])
        free[press] = node(add, start, setup_run)
        loaded[press] = stock

        dry = node(_dry_at, free[press], stock)
        roll = node(_rolling, sheets)
        start = node(max, dry, free[roller])
        free[roller] = node(add, start, roll)

        pack = node(_packing, sheets, qty)
        start = node(max, free[roller], free[bench])
        free[bench] = node(add, start, pack)
        delay = node(_late, free[bench], due)
        delays.append(delay)
        targets.extend((free[bench], delay))
        names.extend((f"order/{order:03d}/ready", f"order/{order:03d}/late"))

    targets.extend(free)
    names.extend(f"machine/{name}/free" for name in _MACHINES)
    finish = node(max, *free)
    targets.extend((finish, node(_overrun, finish), node(_late_count, *delays),
                    node(_total, *delays)))
    names.extend(("shift/finish", "shift/overtime", "shift/late-orders", "shift/late-minutes"))
    return tuple(nodes), tuple(targets), tuple(names)


def _edits(initial, draw):
    plan = list(initial)
    frames = [{}]
    undo = {}
    for _ in range(111):
        job = 11 + 4 * draw.randrange(_JOBS)
        event = draw.randrange(100)
        edit = {}
        if event < 25:  # Customer changes the run length.
            shift = draw.choice((-12, -6, -1, 1, 5, 10))
            edit[job] = max(6, plan[job] + shift)
        elif event < 48:  # Artwork approval arrives earlier or later.
            edit[job + 2] = max(0, plan[job + 2] + draw.choice((-15, -5, 10, 20, 35)))
        elif event < 65:  # Carrier revises a pickup time.
            edit[job + 3] = max(0, plan[job + 3] + draw.choice((-30, -10, 15, 30)))
        elif event < 78:
            edit[job + 1] = (plan[job + 1] + draw.choice((1, 2))) % 3
        elif event < 86:  # Extra units with an agreed extension.
            edit[job] = plan[job] + draw.randrange(2, 11)
            edit[job + 3] = plan[job + 3] + 15
        elif event < 90:  # Morning maintenance estimate.
            edit[draw.randrange(8)] = draw.randrange(0, 46)
        elif event < 95:
            edit = undo
        # The remaining events are unchanged refreshes.
        undo = {index: plan[index] for index in edit} if event < 90 else {}
        for index, value in edit.items():
            plan[index] = value
        frames.append(edit)
    return frames


def case(seed: int):
    """Return the opening inputs, calculation graph, report slots, labels and edits."""
    draw = Random(seed)
    values = [draw.randrange(0, 21) for _ in range(8)]
    values.extend(draw.randrange(3) for _ in range(3))
    for job in range(_JOBS):
        qty, stock = draw.randrange(12, 73), draw.randrange(3)
        release = max(0, 8 * job + draw.randrange(-8, 20))
        due = 8 * job + draw.randrange(75, 136)
        values.extend((qty, stock, release, due))
    initial = tuple(values)
    nodes, targets, names = _plan(initial)
    return initial, nodes, targets, names, _edits(initial, draw)


class _Workshop:
    """Recompute the full board in dispatch order, using only current inputs."""

    def __init__(self, initial, names):
        self.inputs = list(initial)
        self.routes = _routes()
        self.order = sorted((name, i) for i, name in enumerate(names))
        self.dumps = JSONEncoder(ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode

    def apply(self, edits):
        data = self.inputs
        for index, value in edits.items():
            data[index] = value
        free, loaded = data[:8], data[8:11]
        board = []
        late_count = total = 0
        for base, press, roller, bench in self.routes:
            qty, stock, release, due = data[base : base + 4]
            sheets = (qty + 2) // 3
            change = 5 if loaded[press] != stock else 0
            free[press] = max(release, free[press]) + 3 + sheets + change
            loaded[press] = stock
            dry = free[press] + _DRY[stock]
            free[roller] = max(dry, free[roller]) + 2 + 2 * ((sheets + 2) // 3)
            ready = max(free[roller], free[bench]) + 2 + sheets + (qty + 9) // 10
            free[bench] = ready
            delay = max(0, ready - due)
            board.append(ready)
            board.append(delay)
            if delay:
                late_count += 1
                total += delay
        finish = max(free)
        board.extend(free)
        board.extend((finish, max(0, finish - _SHIFT), late_count, total))
        rows = [(name, board[i]) for name, i in self.order]
        return (self.dumps(rows) + "\n").encode("ascii")


def direct(initial, names):
    """Construct a fresh full-rebuild planner for a single edit stream."""
    return _Workshop(initial, names)
