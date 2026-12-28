"""One-result reuse with write invalidation and a bounded discovery budget."""


class _Source:
    def __getitem__(self, i):
        # Resolve the hook after i is computed, even for view[view[j]].
        return self.fetch(i)


class Direct(_Source):
    def __init__(self, values, run):
        self.data = list(values)
        self.fetch = self.data.__getitem__
        self.run = run

    def write(self, i, value):
        self.data[i] = value

    def ask(self, key):
        return self.run(self, key)


class _Trial(_Source):
    def __init__(self, direct, tags, buckets, room):
        self.direct = direct
        self.tags = tags
        self.buckets = buckets
        self.left = room
        self.token = object()
        self.overflow = 0

    def fetch(self, i):
        if self.left:
            self.tags[i % self.buckets] = self.token
            self.left -= 1
        else:
            # The first excess read switches the rest of this execution to
            # the ordinary reader. Never publish this partial certificate.
            self.overflow += 1
            self.fetch = self.direct
        return self.direct(i)


class Reuse(Direct):
    def __init__(self, values, run, effort, *, buckets=256, cap=128, rate=4, floor=8):
        super().__init__(values, run)
        self.effort = effort
        self.buckets, self.cap, self.rate, self.floor = buckets, cap, rate, floor
        self.tags = {}
        self.key = self.token = self.answer = None
        self.work = self.credit = 0
        self.hits = self.trials = self.marks = self.overflows = 0
        self.probes = self.invalidations = self.expirations = 0

    def write(self, i, value):
        if self.token is not None:
            if self.credit < self.rate:
                self.expirations += 1
                self.token = self.answer = None
            else:
                self.credit -= self.rate
                self.probes += 1
                if self.tags.get(i % self.buckets) is self.token:
                    self.invalidations += 1
                    self.token = self.answer = None
        self.data[i] = value

    def ask(self, key):
        same = key == self.key
        if same and self.token is not None:
            self.hits += 1
            result = self.answer
        else:
            self.token = self.answer = None
            # Reserve one unit for starting and one for an overflow.
            room = self.credit // self.rate - 2
            if same and self.floor <= self.work <= room:
                trial = _Trial(self.fetch, self.tags, self.buckets, room)
                result = self.run(trial, key)
                marks = room - trial.left
                self.trials += 1
                self.marks += marks
                self.overflows += trial.overflow
                self.credit -= self.rate * (1 + marks + trial.overflow)
                if not trial.overflow:
                    self.token, self.answer = trial.token, result
            else:
                result = self.run(self, key)
            self.key = key
            self.work = self.effort(key, result)
        self.credit = min(self.cap * self.rate, self.credit + self.work)
        return result


# Three different pure computations. Only the accelerated path needs effort.
def subtotal(view, department):
    count = cents = 0
    for i in range(0, 144, 2):
        if view[i] == department:
            count += 1
            cents += view[i + 1]
    return count, cents


def first_slot(view, group_size):
    for i in range(192):
        if view[i] >= group_size:
            return i
    return None


def tile(view, page):
    start = 64 * page
    return bytes(view[start + 32 + view[i]] for i in range(start, start + 32))


class _Meter:
    """Differential harness only. Both runners get identical read counters."""

    def __init__(self, read):
        self.read = read
        self.count = 0

    def __call__(self, i):
        self.count += 1
        return self.read(i)


def compare(values, run, effort, events, **options):
    direct = Direct(values, run)
    fast = Reuse(values, run, effort, **options)
    direct.fetch = _Meter(direct.fetch)
    fast.fetch = _Meter(fast.fetch)
    q = w = paid = 0
    for event in events:
        prior, balance, reads = paid, fast.credit, direct.fetch.count
        if len(event) == 2:
            direct.write(*event)
            fast.write(*event)
            w += 1
        else:
            d, f, h = direct.fetch.count, fast.fetch.count, fast.hits
            want = direct.ask(*event)
            got = fast.ask(*event)
            assert type(got) is type(want) and got == want
            assert direct.fetch.count - d == fast.work
            assert fast.fetch.count - f == (0 if h < fast.hits else fast.work)
            q += 1
        paid = fast.trials + fast.marks + fast.overflows + fast.probes
        assert 0 <= fast.credit <= fast.rate * fast.cap
        assert fast.rate * (paid - prior) + fast.credit <= balance + direct.fetch.count - reads
        assert fast.rate * paid + fast.credit <= direct.fetch.count
    assert direct.data == fast.data
    return (q, w, direct.fetch.count, fast.fetch.count, fast.hits, fast.trials,
            fast.marks, fast.overflows, fast.probes, fast.invalidations,
            fast.expirations, len(fast.tags))


def examples():
    ledger = ([x for i in range(72) for x in (i % 3, 100 + i)],
              subtotal, lambda key, result: 72 + result[0])
    slots = (list(range(1, 81)) + [0] * 112, first_slot,
             lambda key, result: 192 if result is None else result + 1)
    pages = []
    for p in range(41):
        pages.extend(i % 16 for i in range(32))
        pages.extend(3 * p + i for i in range(32))
    image = (pages, tile, lambda key, result: 2 * len(result))

    billing, booking, drawing = [], [], []
    for t in range(120):
        middle = 40 <= t < 80
        # Subtotal alternates between unrelated and relevant corrections.
        row = 3 * (t % 24) + (0 if middle else 1)
        billing.extend([(2 * row + 1, 500 + t), (0,)])
        # Changing request sizes defeat last-result reuse for the middle phase.
        booking.extend([(150, t), (t if middle else 64,)])
        # The middle 40 requests access pairwise disjoint image pages.
        page = t - 39 if middle else 0
        drawing.extend([(64 * page + 48 + t % 16, 200 - t), (page,)])
    yield "billing", ledger, billing, {}
    yield "booking", slots, booking, {}
    yield "drawing", image, drawing, {}

    dirty = [e for t in range(64) for e in ((1, 900 + t), (0,))]
    aliases = [e for t in range(64) for e in ((3, 900 + t), (0,))]
    yield "dirty", ledger, dirty, {}
    yield "alias", ledger, aliases, {"buckets": 8}
    yield "new-key", slots, [(k,) for k in range(1, 65)], {}
    yield "too-long", slots, [(101,)] * 64, {}
    yield "cheap", slots, [(0, 50)] + [(10,)] * 64, {}
    yield "growth", slots, [(7, 80)] + [(64,)] * 5 + [
        (7, 0), (64,), (45, 80), (64,)], {}
    storm = [(64,)] * 6 + [(150, t) for t in range(512)] + [(64,)]
    yield "storm", slots, storm, {}


def main():
    print("case Q W direct_reads reuse_reads hits trials marks overflow probes "
          "invalid expired buckets_used")
    for name, args, events, opts in examples():
        print(name, *compare(*args, events, **opts))


if __name__ == "__main__":
    main()
