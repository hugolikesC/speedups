"""One-index service with interruptible probes. Run with Python 3.10+."""

from dataclasses import dataclass
from itertools import product


@dataclass
class Work:
    full: int = 0       # probes in completed searches
    prefix: int = 0     # probes discarded before buying
    uses: int = 0       # index reads including triggering calls
    builds: int = 0
    volume: int = 0     # sum of purchased permutation lengths
    misses: int = 0     # price and candidate checks
    peak: int = 0

    def total(self):
        # Per item: one input read, zero-fill, position write, final retirement.
        return self.full + self.prefix + self.uses + 4 * self.volume


def plain(stream):
    result = tuple(data.index(item) for _, data, item in stream)
    return result, sum(result) + len(result)


def scan(data, item, limit):
    for i in range(min(limit, len(data))):
        if data[i] == item:
            return i
    return None


def service(stream, strategy="cap"):
    """cap interrupts scans, late finishes them, run waits for another miss."""
    assert strategy in ("cap", "late", "run")
    owner = candidate = table = None
    balance = 0
    out, w = [], Work()
    for key, data, item in stream:
        if key == owner:
            out.append(table[item])
            w.uses += 1
            continue

        w.misses += 1
        n = len(data)
        price = 4 * n
        different = candidate != key
        if strategy == "run":
            # Only successive misses of the same version accumulate.
            base = 0 if different else balance
            limit = 0 if base >= price else n
        else:
            cancel = different and balance > 0
            base = -balance if cancel else balance
            need = price - base
            limit = need if strategy == "cap" else n

        pos = scan(data, item, limit)
        if pos is not None:
            w.full += pos + 1
            out.append(pos)
            credit = base + pos
            if strategy == "run":
                candidate, balance = key, credit
                continue
            if credit < price:
                if cancel and credit <= 0:
                    balance = -credit
                else:
                    candidate, balance = key, credit
                continue
            # A completed scan crossed the threshold under late accounting.
            assert strategy == "late"
        else:
            w.prefix += limit

        table = None
        table = [0] * n
        for i, value in enumerate(data):
            table[value] = i
        owner, candidate = key, None
        balance = 0 if strategy == "run" else -price
        w.builds += 1
        w.volume += n
        w.peak = max(n, w.peak)
        if pos is None:
            out.append(table[item])
            w.uses += 1
    return tuple(out), w


def optimum(trace):
    """Offline partition into direct singletons or periods holding one index."""
    best = total = 0
    starts = {}
    for key, price, saving in trace:
        # Subtract non-owner demand preceding each possible opening.
        saved, offset = starts.get(key, (0, None))
        opening = best + price - (total - saved)
        offset = opening if offset is None else min(opening, offset)
        saved += saving
        total += saving
        starts[key] = saved, offset
        best = min(best + saving, offset + total - saved)
    return best


def inputs(keys_and_positions):
    versions = {}
    stream = []
    for key, position in keys_and_positions:
        if key not in versions:
            n = {2: 1024, 3: 32}.get(key, 128)
            versions[key] = tuple((37*i + 11*key) % n for i in range(n))
        data = versions[key]
        stream.append((key, data, data[position]))
    return tuple(stream)


def cases():
    yield "browse", [(0, (43*i + 5) % 128) for i in range(96)]
    yield "front", [(0, i % 4) for i in range(96)]
    yield "cold", [(i + 4, 127) for i in range(64)]
    yield "interrupt", [(k, p) for i in range(48)
                        for k, p in ((0, 79 + i), (i + 4, 1))]
    yield "resize", [(2, 1010 + i) for i in range(5)] + [(3, 31 - i % 5) for i in range(120)]
    yield "stop", [(0, p) for p in (96, 105, 104, 100, 107)]
    a, b = ([(k, p) for p in (8, 120, 24, 104, 40, 88, 56, 72)] for k in (0, 1))
    yield "flip", a + (b + b + a + a) * 12


def verify(stream, gate_type=None):
    expected, direct = plain(stream)
    n = len(stream)
    trace = [(key, 4 * len(data), pos)
             for (key, data, _), pos in zip(stream, expected)]
    opt = optimum(trace) + n
    saved = []
    for strategy in ("cap", "late", "run"):
        answer, w = service(iter(stream), strategy)
        assert answer == expected
        saved.append((answer, w))
    cap, late, run = (w for _, w in saved)
    quoted = cap.total() - cap.prefix
    assert opt <= quoted <= cap.total() <= late.total()
    assert cap.total() - n <= min(2 * (direct - n), 3 * (opt - n))
    assert cap.builds == late.builds and cap.volume == late.volume
    if gate_type is not None:
        gate = gate_type()
        bill = n
        for key, price, saving in trace:
            decision = gate.choose(key, saving, price)
            bill += (saving, 0, price)[decision]
        assert quoted == bill
    assert all(out == expected for out, _ in saved)
    return direct, quoted, cap, late.total(), run.total(), opt


def checks(gate_type=None):
    def enumerate_choices(trace, owner=None):
        if not trace:
            return 0
        key, b, s = trace[0]
        keep = (0 if key == owner else s) + enumerate_choices(trace[1:], owner)
        return min(keep, b + enumerate_choices(trace[1:], key))

    prices = ((0, 2, 0), (0, 2, 4), (1, 5, 3), (2, 1, 2))
    for trace in product(prices, repeat=5):
        assert optimum(trace) == enumerate_choices(trace)
    for _, items in cases():
        verify(inputs(items), gate_type)
    alphabet = ((0, 0), (0, 127), (1, 61), (3, 30))
    for seq in product(alphabet, repeat=6):
        # Prefix supplies a resident or a nearly full challenger.
        verify(inputs([(0, 111)] * 4 + list(seq)), gate_type)
    verify((), gate_type)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    checks()
    print("case direct quoted cap late run opt | full prefix uses builds volume misses peak")
    for name, items in cases():
        d, q, c, late, run, opt = verify(inputs(items))
        print(name, d, q, c.total(), late, run, opt, "|", c.full, c.prefix,
              c.uses, c.builds, c.volume, c.misses, c.peak)
