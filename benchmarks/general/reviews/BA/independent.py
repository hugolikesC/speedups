"""Calendar queries. Optional argument: directory of the compared experiment."""

from collections import Counter
import sys


class Reverse:
    """Exact inverted index plus per-slot lists for unlinking old edges."""

    def __init__(self, read, counts):
        self.c = counts
        self.users = {}
        self.held = [[] for _ in range(4)]
        self.live = 0

    def valid(self, slot):
        return self.live & (1 << slot)

    def begin(self, slot):
        bit = 1 << slot
        for key in self.held[slot]:
            self.c['cleanup'] += 1
            rest = self.users[key] ^ bit
            if rest:
                self.users[key] = rest
            else:
                del self.users[key]
        self.held[slot].clear()
        self.live |= bit

    def note(self, slot, key, value):
        self.c['build'] += 1
        mask = self.users.get(key, 0)
        bit = 1 << slot
        if not mask & bit:
            self.c['stores'] += 1
            self.users[key] = mask | bit
            self.held[slot].append(key)

    def changed(self, key):
        if self.live:
            self.c['probes'] += 1
            self.live &= ~self.users.get(key, 0)


class Pages:
    """At most 14 aligned pages. Each 512-bit word packs 128 four-bit owners."""

    def __init__(self, read, counts):
        self.c = counts
        self.words = {}
        self.live = 0

    def valid(self, slot):
        return self.live & (1 << slot)

    def begin(self, slot):
        bit = 1 << slot
        self.live &= ~bit
        # Repeat the surviving four-bit mask over all 128 positions.
        keep = (((1 << 512) - 1) // 15) * self.live
        for page in tuple(self.words):
            self.c['cleanup'] += 1
            word = self.words[page] & keep
            if word:
                self.words[page] = word
            else:
                del self.words[page]
        self.live |= bit

    def note(self, slot, key, value):
        if not self.valid(slot):
            return
        page = key >> 7
        self.c['build'] += 1
        word = self.words.get(page, 0)
        if not word and len(self.words) == 14:
            self.live &= ~(1 << slot)  # decline this fill, never lose a dependency
            self.c['reject'] += 1
            return
        self.c['stores'] += 1
        self.words[page] = word | (1 << (4 * (key & 127) + slot))

    def changed(self, key):
        if self.live:
            self.c['probes'] += 1
            word = self.words.get(key >> 7, 0)
            self.live &= ~(word >> (4 * (key & 127)))


class Eager:
    """Independent first-touch controller for the standalone comparison."""

    def __init__(self, read, compute, index):
        self.read, self.compute = read, compute
        self.c = Counter()
        self.index = index(read, self.c)
        self.lines = [None] * 4

    def changed(self, key):
        self.index.changed(key)

    def ask(self, root):
        slot = root % 4
        old = self.lines[slot]
        if old is not None and old[0] == root:
            self.c['tests'] += 1
            if self.index.valid(slot):
                self.c['hits'] += 1
                return old[1]
        self.c['fills'] += 1
        self.index.begin(slot)

        def trace(key):
            value = self.read(key)
            self.c['notes'] += 1
            self.index.note(slot, key, value)
            return value

        result = self.compute(trace, root)
        self.lines[slot] = (root, result)
        return result


def free_times(read, root):
    """Maximal free intervals of at least three ticks, in chronological order."""
    base, step = read(root)
    start = 0
    result = []
    for t in range(192):
        if read(base + step * t):
            if t - start >= 3:
                result.append((start, t))
            start = t + 1
    if 192 - start >= 3:
        result.append((start, 192))
    return tuple(result)


def calendar(case):
    step = 2048 if case == 'stride' else 1
    data = {i: ((i + 1) << 32, step) for i in range(4)}
    for room in range(1, 5):
        for t in range(192):
            if (t + room) % 11 in (3, 4):
                data[(room << 32) + t * step] = 1

    frames = []
    for t in range(48):
        # A fifth room shares the slot numbering, but no participant reads it.
        key = (5 << 32) + t
        writes = [(key + (4196 if case in ('far', 'stride') else 0), 1)]
        if case == 'edit':
            r = (t // 4) % 4
            base = (r + 1) << 32
            when = 11 * (t // 4 + 1) + 7 - r
            writes = [
                [(base + when, 1)],
                [(base + when, None)],
                [(r, (((r + 1) % 4 + 1) << 32, 1))],
                [(r, (base, 1))],
            ][t % 4]
        asks = tuple(((t + 2 * j) % 5, (t + j) % 4) for j in range(4))
        frames.append((writes, asks))
    return data, frames


def replay(case, factory, index):
    db, frames = calendar(case)
    c = Counter(initial=len(db))

    def read(key):
        c['reads'] += 1
        return db.get(key)

    memo = factory(read, free_times, index) if factory else None
    answers = []
    for writes, asks in frames:
        for key, val in writes:
            c['writes'] += 1
            if val is None:
                db.pop(key, None)
            else:
                db[key] = val
            if memo:
                memo.changed(key)
        for tag, root in asks:
            answer = memo.ask(root) if memo else free_times(read, root)
            answers.append((tag, answer))
            # Account separately from the algorithm's decisions.
            if index is Reverse:
                ix = memo.index
                c['peak'] = max(c['peak'], len(ix.users))
                c['edges'] = max(c['edges'], sum(map(len, ix.held)))
            if index is Pages:
                c['peak'] = max(c['peak'], len(memo.index.words))
    if memo:
        c.update(memo.c)
    del memo
    return answers, c


def edge_checks(factory, index):
    # Shared keys, duplicate reads, absent bindings, replacement in a live
    # slot, capacity overflow, then an update to the surviving old owner.
    db = {0: (31, 31), 1: (31, 32), 2: tuple(128 * i for i in range(18))}
    def gather(get, root):
        return tuple(get(key) for key in get(root))

    memo = factory(db.get, gather, index)
    saved = []
    for step in range(20):
        if step in (2, 17, 19):
            db[31] = step
            memo.changed(31)
        if step == 18:
            del db[31]
            memo.changed(31)
        root = 5 + 4 * step
        db[root] = (32, 31)
        memo.changed(root)
        for r in (0, 1, 2, root):
            for _ in range(3):
                saved.append((memo.ask(r), gather(db.get, r)))
    if index is Pages:
        assert memo.c['reject']
    del memo
    assert all(a == b for a, b in saved)


def cross_product(target):
    def compute(read, root):
        return read(0), read(513)

    for index in (target.Masks, Reverse, Pages):
        data = {0: 3, 513: 9}
        memo = target.Memo(data.get, compute, index)
        for _ in range(3):
            assert memo.ask(0) == (3, 9)
        data[1] = 8
        memo.changed(1)
        assert memo.ask(0) == (3, 9)
        assert memo.c['hits'] == (1 if index is target.Masks else 2)


def main(target=None):
    methods = [('direct', None, None), ('eager', Eager, Reverse), ('packed', Eager, Pages)]
    if target:
        cross_product(target)
        methods += [('W', target.Memo, target.Masks), ('exact', target.Memo, Reverse),
                    ('pages', target.Memo, Pages)]
    for _, factory, index in methods[1:]:
        edge_checks(factory, index)
    cols = 'initial writes reads tests hits deferred fills notes probes sweeps build stores cleanup reject peak edges'.split()
    print('case method answers', *cols)
    for case in ('far', 'parallel', 'stride', 'edit'):
        saved = []
        for name, factory, index in methods:
            answers, counts = replay(case, factory, index)
            saved.append(answers)
            print(case, name, len(answers), *(counts[k] for k in cols))
        assert all(row == saved[0] for row in saved)


if __name__ == '__main__':
    compared = None
    if len(sys.argv) > 1:
        sys.path.insert(0, sys.argv[1])
        import experiment as compared
    main(compared)
