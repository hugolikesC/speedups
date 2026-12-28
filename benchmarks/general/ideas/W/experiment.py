"""Bounded dependency tracking for a few live computations."""

from collections import Counter


SLOTS = 4
BUCKETS = 512
ALL = 255


def _positions(key):
    return key % BUCKETS, BUCKETS + (key // BUCKETS) % BUCKETS


class Masks:
    """Each bit lane represents one traced invocation, across both banks."""

    def __init__(self, read, counts):
        self.c = counts
        self.table = bytearray(2 * BUCKETS)
        self.bits = [0] * SLOTS
        self.live = 0
        self.free = ALL

    def valid(self, slot):
        return self.bits[slot] & self.live

    def begin(self, slot):
        self.live &= ~self.bits[slot]
        if not self.free:
            # Drop every retired lane together. Clear its old owner too.
            self.bits = [b & self.live for b in self.bits]
            self.free = ALL ^ self.live
            keep = bytes(x & self.live for x in range(256))
            self.table = self.table.translate(keep)
            self.c['sweeps'] += 1
        bit = self.free & -self.free
        self.free ^= bit
        self.bits[slot] = bit
        self.live |= bit

    def note(self, slot, key, value):
        a, b = _positions(key)
        bit = self.bits[slot]
        self.table[a] |= bit
        self.table[b] |= bit

    def changed(self, key):
        if self.live:
            self.c['probes'] += 1
            a, b = _positions(key)
            self.live &= ~(self.table[a] & self.table[b])


class Memo:
    """Call changed(key) on every binding change, then ask(root) as needed."""

    def __init__(self, read, compute, index=Masks):
        self.c = Counter()
        self.read = read
        self.compute = compute
        self.index = index(read, self.c)
        self.lines = [None] * SLOTS
        self.candidate = [None] * SLOTS
        self.pause = [0] * SLOTS
        self.unproven = [False] * SLOTS

    def changed(self, key):
        self.index.changed(key)

    def ask(self, root):
        slot = root % SLOTS
        line = self.lines[slot]
        same = line is not None and line[0] == root
        if same:
            self.c['tests'] += 1
            if self.index.valid(slot):
                self.c['hits'] += 1
                self.pause[slot] = 0
                self.unproven[slot] = False
                return line[1]
            # Two successive fills lost before their first hit trigger a pause.
            if self.pause[slot]:
                self.pause[slot] -= 1
                self.c['deferred'] += 1
                return self.compute(self.read, root)

        # A first miss never pays to trace or displace a resident result.
        if self.candidate[slot] != root:
            self.candidate[slot] = root
            return self.compute(self.read, root)

        self.candidate[slot] = None
        self.pause[slot] = 6 if same and self.unproven[slot] else 0
        self.unproven[slot] = True
        self.c['fills'] += 1
        self.index.begin(slot)

        def observe(key):
            value = self.read(key)
            self.c['notes'] += 1
            self.index.note(slot, key, value)
            return value

        result = self.compute(observe, root)
        self.lines[slot] = root, result
        return result


# Comparisons use exactly the same admission rule and result slots.
class Push:
    """Exact sparse sets, tested on every change."""

    def __init__(self, read, counts):
        self.c = counts
        self.deps = [None] * SLOTS

    def valid(self, slot):
        return self.deps[slot] is not None

    def begin(self, slot):
        self.deps[slot] = set()

    def note(self, slot, key, value):
        self.deps[slot].add(key)

    def changed(self, key):
        for i, keys in enumerate(self.deps):
            if keys is not None:
                self.c['probes'] += 1
                if key in keys:
                    self.deps[i] = None


class Pull(Push):
    """Check the saved key/value pairs before a hit."""

    def __init__(self, read, counts):
        super().__init__(read, counts)
        self.read = read

    def begin(self, slot):
        self.deps[slot] = {}

    def note(self, slot, key, value):
        self.deps[slot][key] = value

    def changed(self, key):
        pass

    def valid(self, slot):
        if self.deps[slot] is None:
            return False
        for key, old in self.deps[slot].items():
            self.c['checks'] += 1
            if self.read(key) != old:
                self.deps[slot] = None
                return False
        return True


def path(read, key):
    """Follow parent links and report the first lowest cumulative balance."""
    total = low = first = steps = 0
    for _ in range(160):
        row = read(key)
        if row is None:
            break
        key, delta = row
        steps += 1
        total += delta
        if total < low:
            low, first = total, steps
    return steps, total, low, first


def _key(i):
    return (i * 1000003) % (1 << 30)


def _row(i):
    return _key(i + 1), i % 37 - 18


def frames(case):
    roots = tuple(_key(i * 4097) for i in range(SLOTS))
    for t in range(64):
        requests = roots
        j = 35000 + t
        # Move an unrelated row to a fresh address. Notify both addresses.
        writes = [(_key(j), None), (_key(100000 + t), _row(j))]
        if case == 'scatter':
            j = 35000 + (t * 2437) % 29000
            moved = 100000 + (t * 7907) % 45000
            writes = [(_key(j), None), (_key(moved), _row(j))]
        elif case == 'mixed':
            phase = t % 8
            x = 4097 * ((t // 8) % SLOTS) + 27
            if phase == 0:
                writes = [(_key(x), None)]
            elif phase == 1:
                writes = [(_key(x), (_key(22000 + t), -70))]
            elif phase == 2:
                writes = [(_key(x), _row(x))]
            requests += (_key(40000 + t),)
        elif case == 'cold':
            requests = tuple(_key(40000 + 4 * t + i) for i in range(SLOTS))
        elif case == 'alias':
            writes = [(k ^ (BUCKETS ** 2), (0, t)) for k in roots]
        elif case == 'dirty':
            writes = [(k, (_key(i * 4097 + 1), t)) for i, k in enumerate(roots)]
        elif case != 'moves':
            raise ValueError(case)
        # Delivery tags change and repeat. They do not identify computations.
        yield writes, [((t * 7 + i) % 13, k) for i, k in enumerate(requests)]


def replay(case, index):
    db = {_key(i): _row(i) for i in range(65536)}
    c = Counter()

    def read(key):
        c['reads'] += 1
        return db.get(key)

    def run(get, root):
        c['runs'] += 1
        return path(get, root)

    memo = Memo(read, run, index) if index else None
    output = []
    for writes, requests in frames(case):
        for key, value in writes:
            if value is None:
                db.pop(key, None)
            else:
                db[key] = value
            c['writes'] += 1
            if memo:
                memo.changed(key)
        for label, root in requests:
            answer = memo.ask(root) if memo else run(read, root)
            output.append((label, answer))
            if index in (Push, Pull):
                # Accounting only, outside all cache decisions.
                held = sum(len(d) for d in memo.index.deps if d is not None)
                c['peak'] = max(c['peak'], held)
    if memo:
        c.update(memo.c)
    c['asks'] = len(output)
    return output, c


def main():
    columns = ('asks writes runs reads tests hits deferred fills notes '
               'checks probes sweeps peak').split()
    print('case method', *columns)
    for case in ('moves', 'scatter', 'mixed', 'cold', 'alias', 'dirty'):
        expected, direct = replay(case, None)
        print(case, 'Direct', *(direct[k] for k in columns))
        for index in (Pull, Push, Masks):
            actual, counts = replay(case, index)
            assert actual == expected, (case, index)
            print(case, index.__name__, *(counts[k] for k in columns))


if __name__ == '__main__':
    main()
