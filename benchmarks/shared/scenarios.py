"""Fixed synthetic applications. The oracle uses ordinary complete lists on every page."""
import json
from random import Random

NAMES = ("invoice", "telemetry", "dispatch", "flash")


def invoice(data):
    qty, cents, discount = map(int, data.split(b","))
    net = qty * cents * (10000 - discount) // 10000
    return qty, net, net


def telemetry(data):
    reading = json.loads(data)
    samples = reading["measurement"]["kpa"]
    peak = max(samples)
    return sum(samples), int(peak > reading["limit"]), peak


def decode(data):
    return tuple(map(int, data.split(b"|")))


def plan(row):
    units, ready, cycle, setup, yield_pm, watts = row
    attempts = (units * 1000 + yield_pm - 1) // yield_pm
    return units, ready, cycle * attempts, setup, watts


def cost(row):
    units, ready, active, setup, watts = row
    return units, ready, active + setup, active * watts


def schedule(row):
    units, ready, duration, energy = row
    return units, energy, (duration, ready + duration)


def compose(a, b):
    # Each pair denotes arrival -> max(arrival + duration, finish_from_zero).
    return a[0] + b[0], max(a[1] + b[0], b[1])


def flash(data):
    return len(data), data.count(b"\x00"), data.count(b"\xff")


def generate(name, seed, *, tiny=False):
    """Return the shared transform chain, initial tuple and producer events."""
    rng = Random(seed)
    pick = rng.randrange
    if name == "invoice":
        stages, size, steps = (invoice,), 1280, 48

        def piece(i):
            return f"{1+pick(40)},{10+pick(8000)},{25*pick(81)}".encode("ascii")
    elif name == "telemetry":
        stages, size, steps = (telemetry,), 384, 36

        def piece(i):
            base = 710 + pick(60)
            row = {"sensor": f"line-{i % 12}/inlet-{i % 47}", "limit": 800,
                   "measurement": {"kpa": [base+pick(50) for _ in range(12)]}}
            return json.dumps(row, separators=(",", ":")).encode("ascii")
    elif name == "dispatch":
        stages, size, steps = (decode, plan, cost, schedule), 768, 44

        def piece(i):
            fields = (1+pick(30), 70*(i % size)+pick(30), 1+pick(5),
                      4+pick(16), 900+pick(101), 240+pick(1200))
            return "|".join(map(str, fields)).encode("ascii")
    elif name == "flash":
        stages, size, steps = (flash,), 512, 32

        def piece(i):
            return rng.randbytes(192)
    else:
        raise ValueError(name)

    if tiny:
        size, steps = 24, 10
    initial = tuple(piece(i) for i in range(size))
    n, events = size, []
    for t in range(steps):
        if name == "dispatch" and t % 4 != 3:
            length = 1 + pick(n // 4)
            start = pick(n - length + 1)
            target = (start + 1 + pick(n - length)) % (n - length + 1)
            events.append(("move", start, start+length, target))
            continue
        if name == "flash":
            start, remove, add = 0, n, n
        elif name == "invoice" and t == steps // 2:
            start, remove, add = 0, 0, 0
        elif name != "dispatch" and t % 13 in (4, 9):
            start = pick(n-1)
            remove, add = (0, 2) if t % 13 == 4 else (2, 0)
        else:
            remove = add = 12 if t % 9 == 8 else 1 + pick(3)
            start = pick(n - remove + 1)
        pieces = tuple(piece(start+j) for j in range(add))
        events.append(("replace", start, start+remove, pieces))
        n += add - remove
    return stages, initial, tuple(events)


def apply_copy(rows, event):
    op, i, j, arg = event
    if op == "replace":
        return rows[:i] + list(arg) + rows[j:]
    if op != "move":
        raise ValueError(op)
    rest = rows[:i] + rows[j:]
    return rest[:arg] + rows[i:j] + rest[arg:]


def reference(name, rows):
    """Independent formulas. A dispatch finish time is simulated in queue order."""
    x = y = peak = duration = finish = 0
    for piece in rows:
        if name == "invoice":
            units, price, rate = (int(v) for v in piece.decode().split(","))
            subtotal = units * price
            net = subtotal - (subtotal * rate + 9999) // 10000
            x += units
            y += net
            peak = max(peak, net)
        elif name == "telemetry":
            sample = json.loads(piece.decode())
            values = sample["measurement"]["kpa"]
            x += sum(values)
            y += any(v > sample["limit"] for v in values)
            peak = max(peak, *values)
        elif name == "dispatch":
            units, ready, cycle, setup, good, watts = map(int, piece.decode().split("|"))
            active = -(-1000 * units // good) * cycle
            x += units
            y += watts * active
            duration += setup + active
            finish = max(finish, ready) + setup + active
        elif name == "flash":
            x += len(piece)
            y += piece.count(0)
            peak = max(peak, piece.count(255))
        else:
            raise ValueError(name)
    return x, y, (duration, finish) if name == "dispatch" else peak
