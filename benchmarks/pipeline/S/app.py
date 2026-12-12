"""Eligibility reports during a staged migration to a new report renderer."""
from json import JSONEncoder
from operator import itemgetter
from random import Random


_CELLS = ("Sydney", "Tokyo", "Dublin", "São Paulo", "Montréal",
          "Osaka", "London", "Seattle", "Malmö", "Zürich")
_PER_CELL = 12
_STRIDE = 2 + 4 * _PER_CELL


def _service(enabled, online):
    if not enabled:
        return "paused"
    return None if online else "offline"


def _exception(pin, build, minimum):
    if pin == "hold":
        return "held"
    if build < minimum:
        return "upgrade"
    return "active" if pin == "pilot" else None


def _plan(tier, starter_allowed):
    return "plan" if tier == "starter" and not starter_allowed else None


def _wave(bucket, limit):
    return "active" if bucket < limit else "waiting"


def _resolve(service, exception, plan, wave):
    return service or exception or plan or wave


def _active(*statuses):
    return statuses.count("active")


def _total(*counts):
    return sum(counts)


def _report(inputs):
    nodes, names, targets, counts = [], [], [], []

    def node(fn, *parents):
        nodes.append((fn, parents))
        return inputs + len(nodes) - 1

    for i, cell in enumerate(_CELLS):
        base = 4 + i * _STRIDE
        service = node(_service, 0, base)
        limit = node(min, 2, base + 1)
        statuses = []
        for j in range(_PER_CELL):
            pos = base + 2 + 4 * j
            exception = node(_exception, pos + 3, pos, 1)
            plan = node(_plan, pos + 1, 3)
            wave = node(_wave, pos + 2, limit)
            statuses.append(node(_resolve, service, exception, plan, wave))
            names.append(f"{cell}/workspace-{j + 1:02d}")
        targets.extend(statuses)
        counts.append(node(_active, *statuses))
    names.extend(f"{cell}/active" for cell in _CELLS)
    names.append("fleet/active")
    targets.extend(counts)
    targets.append(node(_total, *counts))
    return tuple(nodes), tuple(targets), tuple(names)


def _initial(rng):
    # Master switch, minimum connector build, percentage, starter access.
    slots = [1, 18, 25, 0]
    for i in range(len(_CELLS)):
        slots.extend((1, 60 + 10 * (i % 5)))  # Cell online, exposure ceiling.
        for _ in range(_PER_CELL):
            build = rng.randrange(16, 23)
            tier = "starter" if rng.randrange(3) == 0 else "team"
            bucket = rng.randrange(100)
            flag = rng.randrange(20)
            pin = "hold" if flag == 0 else "pilot" if flag == 1 else None
            slots.extend((build, tier, bucket, pin))
    return tuple(slots)


def _frames(initial, rng):
    state = list(initial)
    maintenance = 4 + 3 * _STRIDE
    # Changes to the release policy, a cell outage and a temporary fleet pause.
    scheduled = {
        12: {2: 45}, 24: {3: 1}, 31: {maintenance: 0}, 32: {maintenance: 1},
        40: {2: 65}, 52: {1: 19}, 61: {0: 0}, 62: {0: 1},
        75: {2: 85}, 86: {5: 100}, 96: {3: 0}, 104: {2: 100},
    }
    frames = [{}]
    for event in range(1, 112):
        if event in scheduled:
            edits = scheduled[event]
        elif event % 23 == 0:
            edits = {}  # Read-only poll.
        else:
            pos = 6 + rng.randrange(len(_CELLS)) * _STRIDE + 4 * rng.randrange(_PER_CELL)
            kind = rng.randrange(10)
            if event % 17 == 0:
                edits = {pos: state[pos]}  # Repeated connector notification.
            elif kind < 5:
                edits = {pos: state[pos] + 1}
            elif kind < 7:
                edits = {pos + 1: "team" if state[pos + 1] == "starter" else "starter"}
            elif kind < 9:
                pin = rng.choice(("hold", "pilot")) if state[pos + 3] is None else None
                edits = {pos + 3: pin}
            else:
                # Onboarding ends a temporary pilot but preserves a manual hold.
                edits = {pos: max(19, state[pos]), pos + 1: "team"}
                if state[pos + 3] == "pilot":
                    edits[pos + 3] = None
        frames.append(edits)
        for index, value in edits.items():
            state[index] = value
    return frames


def case(seed: int) -> tuple:
    """Return slots, calculation nodes, targets, labels and replacement frames."""
    rng = Random(seed)
    initial = _initial(rng)
    nodes, targets, names = _report(len(initial))
    return initial, nodes, targets, names, _frames(initial, rng)


class _Direct:
    """Full per-request policy evaluation, keeping only inputs and fixed layout."""

    def __init__(self, initial, names):
        self.state = list(initial)
        self.blocks = tuple((b, range(b + 2, b + _STRIDE, 4))
                            for b in range(4, len(initial), _STRIDE))
        # Names are distinct, so the wire permutation is fixed for this instance.
        order = sorted(range(len(names)), key=names.__getitem__)
        self.keys = tuple(names[i] for i in order)
        self.reorder = itemgetter(*order)
        # Every result is a fresh list of pairs of scalar values.
        self.encode = JSONEncoder(ensure_ascii=True, separators=(",", ":"),
                                  allow_nan=False, check_circular=False).encode

    def apply(self, edits) -> bytes:
        data = self.state
        for index, value in edits.items():
            data[index] = value
        enabled, minimum, percent, starter = data[:4]
        results, counts = [], []
        for base, slots in self.blocks:
            if not enabled or not data[base]:
                results.extend(["offline" if enabled else "paused"] * _PER_CELL)
                counts.append(0)
                continue
            limit = min(percent, data[base + 1])
            row = []
            for pos in slots:
                pin = data[pos + 3]
                if pin == "hold":
                    status = "held"
                elif data[pos] < minimum:
                    status = "upgrade"
                elif pin == "pilot":
                    status = "active"
                elif not starter and data[pos + 1] == "starter":
                    status = "plan"
                elif data[pos + 2] >= limit:
                    status = "waiting"
                else:
                    status = "active"
                row.append(status)
            counts.append(row.count("active"))
            results.extend(row)
        results.extend(counts)
        results.append(sum(counts))
        rows = list(zip(self.keys, self.reorder(results)))
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names) -> _Direct:
    return _Direct(initial, names)
