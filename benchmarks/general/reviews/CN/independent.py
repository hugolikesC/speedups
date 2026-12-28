"""Compare checkpoint reuse with guided, guarded replay. No clock required."""

from collections import Counter

B = 32
BANK = 32


class Port:
    def __init__(self, initial, counts):
        self.data = list(initial)
        self.c = counts

    def read(self, key):
        self.c["reads"] += 1
        return self.data[key]

    def write(self, key, value):
        self.c["writes"] += 1
        self.data[key] = value


def finish(port, replies):
    c = port.c
    c["items"] += len(replies)
    c["state"] += len(port.data)
    return tuple(replies), tuple(port.data)


class Direct:
    def __init__(self, step):
        self.step = step

    def run(self, initial, seq, c):
        p = Port(initial, c)
        c["steps"] += len(seq)
        return finish(p, [self.step(p, t) for t in seq])


def exact(seq, i, span, c):
    c["tests"] += 1
    c["test_tokens"] += len(span)
    return span == seq[i:i + len(span)]


def equal_state(data, snapshot, c):
    for x, y in zip(data, snapshot):
        c["checked"] += 1
        if x != y:
            return False
    return True


class Ends(Direct):
    """Independent baseline. Compare both ends, then seek state convergence."""
    def __init__(self, step):
        super().__init__(step)
        self.previous = []

    def run(self, initial, seq, c):
        if len(seq) > BANK * B:
            self.previous = []
            return super().run(initial, seq, c)
        p = Port(initial, c)
        out, old, new = [], self.previous, []
        left, right = 0, len(seq)
        a, b = 0, len(old)
        if old and equal_state(initial, old[0][1], c):
            while a < b:
                span = old[a][0]
                if left + len(span) > right or not exact(seq, left, span, c):
                    break
                left += len(span)
                a += 1
            if a:
                new.extend(old[:a])
                for record in new:
                    out.extend(record[3])
                p.data[:] = new[-1][2]
                c["restored"] += len(initial)
        while a < b:
            span = old[b - 1][0]
            if right - len(span) < left or not exact(seq, right - len(span), span, c):
                break
            right -= len(span)
            b -= 1

        def execute(span):
            before = new[-1][2] if new else initial
            reply = tuple(self.step(p, t) for t in span)
            new.append((span, before, tuple(p.data), reply))
            out.extend(reply)
            c["steps"] += len(span)
            c["store"] += 1
            c["snapshot"] += len(initial)

        while left < right:
            span = seq[left:min(left + B, right)]
            c["new_tokens"] += len(span)
            execute(span)
            left += len(span)
        for j in range(b, len(old)):
            if equal_state(p.data, old[j][1], c):
                for k in range(j, len(old)):
                    out.extend(old[k][3])
                    new.append(old[k])
                p.data[:] = old[-1][2]
                c["restored"] += len(initial)
                break
            execute(old[j][0])
        # Fragmentation can exceed the bank. Drop that version as a unit.
        self.previous = new if len(new) <= BANK else []
        c["kept"] += len(self.previous)
        return finish(p, out)


class Trace:
    def __init__(self, port):
        self.port = port
        self.need, self.put = {}, {}

    def read(self, key):
        self.port.c["traced"] += 1
        v = self.port.read(key)
        if len(self.need) + len(self.put) <= 32 and key not in self.put:
            self.need.setdefault(key, v)
        return v

    def write(self, key, v):
        self.port.c["traced"] += 1
        if len(self.need) + len(self.put) <= 32:
            self.put[key] = v
        self.port.write(key, v)


def anchor(seq, i):
    return seq[i], seq[i + B // 2], seq[i + B - 1]


class Neighbor(Direct):
    """Predict the next previous record before using a single-anchor index."""
    def __init__(self, step):
        super().__init__(step)
        self.old = []
        self.last = {}

    def locate(self, seq, i, hint, c):
        first = None
        failures = 0
        for j in range(i, min(i + B, len(seq) - B + 1)):
            key = anchor(seq, j)
            if j == i:
                first = key
            c["probes"] += 1
            candidate = None
            if hint < len(self.old):
                c["pred"] += 1
                if self.old[hint][0] == key:
                    candidate = hint
            if candidate is None:
                c["lookups"] += 1
                candidate = self.last.get(key)
            if candidate is not None:
                if exact(seq, j, self.old[candidate][1], c):
                    return j, key, candidate
                failures += 1
                if failures == 4:
                    break
        return i, first, None

    def run(self, initial, seq, c):
        p = Port(initial, c)
        out, new, last = [], [], {}
        i = hint = misses = 0
        while i + B <= len(seq) and len(new) < BANK:
            if self.old:
                j, key, pos = self.locate(seq, i, hint, c)
                while i < j:
                    out.append(self.step(p, seq[i]))
                    c["steps"] += 1
                    i += 1
            else:
                key, pos = anchor(seq, i), None
                c["seeded"] += 1
            record = None
            if pos is None:
                span = seq[i:i+B]
                c["new_tokens"] += B
                hint += 1
            else:
                hint = pos + 1
                _, span, need, put, reply = self.old[pos]
                for k, expected in need:
                    c["checked"] += 1
                    if p.data[k] != expected:
                        c["stale"] += 1
                        break
                else:
                    for k, v in put:
                        p.data[k] = v
                    c["restored"] += len(put)
                    c["hits"] += 1
                    record = self.old[pos]
            if record is None:
                t = Trace(p)
                reply = tuple(self.step(t, command) for command in span)
                c["steps"] += B
                pairs = len(t.need) + len(t.put)
                if pairs <= 32:
                    record = key, span, tuple(t.need.items()), tuple(t.put.items()), reply
                    c["store"] += 1
                    c["pairs"] += pairs
                else:
                    c["overflow"] += 1
                misses += 1
            else:
                misses = 0
            out.extend(reply)
            if record is not None:
                last[key] = len(new)
                new.append(record)
                c["indexed"] += 1
            i += B
            if misses == 4 and (self.old or not new):
                break
        for j in range(i, len(seq)):
            out.append(self.step(p, seq[j]))
            c["steps"] += 1
        self.old, self.last = new, last
        return finish(p, out)


def screened(ordinary):
    """Choose once using only the first input, before recording any steps."""
    class Screen(Direct):
        engine = None

        def run(self, initial, seq, c):
            if self.engine is None:
                n = min(BANK, len(seq) // B)
                distinct = {anchor(seq, i * B) for i in range(n)}
                c["survey"] += n
                c["distinct"] += len(distinct)
                use_hint = n >= 4 and 2 * len(distinct) <= n
                c["ordinary"] = int(not use_hint)
                self.engine = (Neighbor if use_hint else ordinary)(self.step)
            return self.engine.run(initial, seq, c)
    return Screen


def climate(p, command):
    """Hysteresis on temperature readings grouped by room."""
    room, temp = divmod(command, 64)
    prior = p.read(room)
    heating = int(temp < 18 or (temp <= 22 and prior))
    if heating != prior:
        p.write(room, heating)
    return room, heating, heating != prior


def scenarios():
    # Sixteen room logs of 48 measurements. Edit the last reading of room 0.
    blocks = tuple(tuple(64 * room + 16 + (h * 7 + h // 5 + room) % 10
                         for h in range(48)) for room in range(16))
    rest = sum(blocks[1:], ())
    base = (0,) * 16
    fixed, shifts, alternate = [], [], []
    warmer = tuple(t + 4 for t in rest)
    readings = (23, 17, 24, 16, 25, 15, 26, 14)
    for version, reading in enumerate(readings):
        head = blocks[0][:-1] + (reading,)
        fixed.append((base, head + rest))
        shifts.append((base, head + (20,) * (version % 2) + rest))
        alternate.append((base, head + (warmer if version % 2 else rest)))
    yield "rooms", fixed
    yield "shift", shifts
    yield "alternate", alternate

    # A single room with 24 hourly samples per day, mostly in the deadband.
    days = tuple(16 if h == 3 + d % 5 else 24 if h == 13 + d % 7 else 20
                 for d in range(32) for h in range(24))
    yield "daily", [((0,), days[:3] + (reading,) + days[4:])
                    for reading in readings]
    # A flat first log makes an unreliable sample of later traffic.
    yield "drift", [(base, days)] + alternate[1:]
    # Every version changes the starting latch of every room. All samples
    # are neutral, so the initial difference remains live at every step.
    neutral = tuple(64 * (i // 48) + 18 + i % 5 for i in range(768))
    yield "latches", [((v % 2,) * 16, (18 + v // 3, 19 + v % 3) + neutral[2:])
                      for v in range(8)]


def run(model, step, runs, expected):
    calls = 0

    def counted(port, token):
        nonlocal calls
        calls += 1
        return step(port, token)

    engine = model(counted)
    c = Counter()
    saved = []
    for (initial, seq), want in zip(runs, expected):
        result = engine.run(initial, seq, c)
        assert result == want and len(result[0]) == len(seq)
        if isinstance(engine, Neighbor):
            assert len(engine.old) <= BANK and len(engine.last) <= len(engine.old)
        elif isinstance(engine, Ends):
            assert len(engine.previous) <= BANK
        saved.append(result)
    del engine
    assert saved == expected and c["steps"] == calls
    return c


def machine(p, t):
    if t == 0:
        p.write(0, 0)
    elif t == 1:
        p.write(0, p.read(0) + 1)
    else:
        p.write(1, p.read(p.read(0) % 2) + t)
    return p.read(1), p.read(0)


def checks(methods):
    from itertools import product

    runs = []
    for core in product(range(3), repeat=4):
        body = (0,) * 4 + core + (2,) * 24
        runs.extend([((5, 1), body * 2), ((0, 3), (1,) + body * 2),
                     ((7, 3), body + body[::-1] + (0,)), ((1, 3), ())])
    d = Direct(machine)
    want = [d.run(s, q, Counter()) for s, q in runs]
    for _, model in methods:
        run(model, machine, runs, want)


def main(target=None):
    methods = [("direct", Direct), ("ends", Ends), ("neighbor", Neighbor)]
    if target is not None:
        methods.extend((("target", target), ("screen", screened(target))))
    checks(methods)
    print("case model commands steps reads writes state triples pred lookups tests "
          "test_tokens new_tokens traced checked restored stores pairs snapshots "
          "indexed replaced evicted overflow stale hits survey distinct")
    for name, runs in scenarios():
        assert len(set(runs)) == len(runs)
        first = runs[0][1]
        starts = range(0, len(first) - B + 1, B)
        print(name, "cold blocks / distinct spans / distinct triples", len(starts),
              len({first[i:i+B] for i in starts}), len({anchor(first, i) for i in starts}))
        d = Direct(climate)
        want = [d.run(s, q, Counter()) for s, q in runs]
        for label, model in methods:
            c = run(model, climate, runs, want)
            if label == "target" or c["ordinary"]:
                c["test_tokens"] = B * c["tests"]
                c["new_tokens"] = B * c["slices"]
                c["pairs"] = c["guards"] + c["patches"]
                c["lookups"] = c["probes"]
                c["indexed"] = c["store"]
            if label == "ends":
                c["indexed"] = c["kept"]
            print(name, label, c["items"], c["steps"], c["reads"], c["writes"],
                  c["state"], c["seeded"] + c["probes"], c["pred"], c["lookups"],
                  c["tests"], c["test_tokens"], c["new_tokens"], c["traced"],
                  c["checked"], c["restored"], c["store"], c["pairs"],
                  c["snapshot"], c["indexed"], c["replace"], c["evict"],
                  c["overflow"], c["stale"], c["hits"], c["survey"], c["distinct"])


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import Replay
        main(Replay)
    else:
        main()
