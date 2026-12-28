"""Online choice of direct work or one retained index. Run with Python 3.10+."""

from dataclasses import dataclass


DIRECT, USE, BUILD = range(3)


class Gate:
    """Integer version keys, positive fixed build prices, known query savings."""

    __slots__ = ("owner", "candidate", "balance")

    def __init__(self):
        self.owner = self.candidate = None
        self.balance = 0

    def choose(self, key, saving, price):
        if saving <= 0:
            return DIRECT
        if self.owner == key:
            return USE

        # Negative balance protects the resident. Positive backs one challenger.
        t = self.balance
        if t <= 0 or key == self.candidate:
            t += saving
        elif saving <= t:
            self.balance = t - saving
            return DIRECT
        else:
            t = saving - t

        if t < price:
            self.candidate = key   # ignored while balance <= 0
            self.balance = t
            return DIRECT
        self.owner = key
        self.balance = -price
        return BUILD


# Each price quote is (direct reads, indexed reads, lifetime build price).
# Builders report (index, construction reads, writes, retained slots).


class Signal:
    """Sum integer samples in a half-open interval."""

    @staticmethod
    def prices(n, q):
        return q[1] - q[0], 2, 3 * n + 2

    @staticmethod
    def direct(data, q):
        return sum(data[i] for i in range(*q))

    @staticmethod
    def build(data):
        prefix = [0]
        running = 0
        for x in data:
            running += x
            prefix.append(running)
        return prefix, len(data), len(prefix), len(prefix)

    @staticmethod
    def use(prefix, q):
        return prefix[q[1]] - prefix[q[0]]


class Routes:
    """Count arrivals on one of 16 routes in an event log."""

    @staticmethod
    def prices(n, q):
        return n, 1, 3 * n + 32

    @staticmethod
    def direct(data, q):
        return data.count(q)

    @staticmethod
    def build(data):
        bins = [0] * 16
        for route in data:
            bins[route] += 1
        n = len(data)
        return bins, 2 * n, n + len(bins), len(bins)

    @staticmethod
    def use(bins, q):
        return bins[q]


class Walk:
    """Follow k in [0, 255] successors from a vertex of a functional graph."""

    @staticmethod
    def prices(n, q):
        return q[1], 2 * q[1].bit_count(), 28 * n + 16

    @staticmethod
    def direct(data, q):
        x, k = q
        for _ in range(k):
            x = data[x]
        return x

    @staticmethod
    def build(data):
        row = data
        powers = [row]
        reads = 0
        for _ in range(7):
            row = [row[v] for v in row]
            reads += 2 * len(row)
            powers.append(row)
        slots = len(powers) + reads // 2
        return powers, reads, slots, slots

    @staticmethod
    def use(powers, q):
        x, k = q
        while k:
            bit = k & -k
            x = powers[bit.bit_length() - 1][x]
            k -= bit
        return x


def baseline(app, stream):
    return [app.direct(data, q) for _, data, q in stream]


@dataclass
class Bill:
    requests: int = 0
    baseline: int = 0
    bypass: int = 0
    builds: int = 0
    direct_reads: int = 0
    probe_reads: int = 0
    build_reads: int = 0
    writes: int = 0
    retired: int = 0
    peak: int = 0

    def work(self):
        return (self.direct_reads + self.probe_reads + self.build_reads
                + self.writes + self.retired)


def adaptive(app, stream):
    gate, bill, out = Gate(), Bill(), []
    table, live = None, 0
    for key, data, q in stream:
        d, h, b = app.prices(len(data), q)
        bill.requests += 1
        bill.baseline += d
        choice = gate.choose(key, d - h, b)
        if choice == DIRECT:
            out.append(app.direct(data, q))
            bill.direct_reads += d
            bill.bypass += 1
            continue
        if choice == BUILD:
            table = None  # release before constructing the replacement
            bill.retired += live
            table, reads, writes, live = app.build(data)
            assert reads + writes + live == b
            bill.builds += 1
            bill.build_reads += reads
            bill.writes += writes
            bill.peak = max(bill.peak, live)
        out.append(app.use(table, q))
        bill.probe_reads += h
    bill.retired += live
    return out, bill


def example(app, keys):
    """Generate immutable versions and queries outside both query loops."""
    versions = {}
    stream = []
    for t, key in enumerate(keys):
        if key not in versions:
            n = 128 + 32 * (key % 5)
            if app is Signal:
                data = tuple((7*i*i + (key+1)*i) % 211 - 105 for i in range(n))
            elif app is Routes:
                data = tuple((i*i + i//7 + key + (key//16)*i) % 16 for i in range(n))
            else:
                n = (31, 37, 41, 43, 47)[key % 5]
                data = tuple((3*i + 5*key + 1) % n for i in range(n))
            versions[key] = data
        data = versions[key]
        n = len(data)
        if app is Signal:
            q = (t % (n//4), n - (7*t % (n//4)))
        elif app is Routes:
            q = (3*t + key) % 16
        else:
            q = (t % n, 48 + (17*t) % 208)
        stream.append((key, data, q))
    return stream


def patterns():
    phases = [0]*64 + list(range(2, 66)) + [1]*64 + list(range(66, 130)) + [0]*64
    return (("hot", [0]*128), ("switch", phases), ("cold", range(128)))


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for app in (Signal, Routes, Walk):
        for name, keys in patterns():
            stream = example(app, keys)
            want = baseline(app, stream)
            got, bill = adaptive(app, iter(stream))
            assert got == want
            assert bill.work() <= 2 * bill.baseline
            if name == "cold":
                assert not bill.builds
            print(app.__name__, name, bill, "work", bill.work())


if __name__ == "__main__":
    main()
