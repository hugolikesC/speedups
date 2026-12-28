"""Demand-driven memoization of pure functions of packed byte ranges."""

from array import array
from collections import OrderedDict
from dataclasses import dataclass
from random import Random


@dataclass
class Counts:
    calls: int = 0
    visits: int = 0
    probes: int = 0
    hits: int = 0
    compared: int = 0
    copied: int = 0
    inserts: int = 0
    evictions: int = 0
    clashes: int = 0
    pauses: int = 0
    live: int = 0
    peak: int = 0


class Direct:
    def __init__(self, kernel):
        self.kernel = kernel
        self.counts = Counts()

    def run(self, data, requests):
        return [(token, self.one(data, start, stop)) for token, start, stop in requests]

    def one(self, data, start, stop):
        self.counts.calls += 1
        self.counts.visits += stop - start
        return self.kernel(data, start, stop)


class FullKeys(Direct):
    """A full slice per eligible request, with exact dictionary lookup and LRU."""

    def __init__(self, kernel):
        super().__init__(kernel)
        self.cache = OrderedDict()

    def one(self, data, start, stop):
        n = stop - start
        if not 32 <= n <= 256:
            return super().one(data, start, stop)
        s = self.counts
        s.probes += 1
        key = data[start:stop]
        if key is not data:
            s.copied += n
        value = self.cache.get(key)
        if value is not None:
            s.hits += 1
            s.compared += n
            self.cache.move_to_end(key)
            return value
        value = super().one(data, start, stop)
        if len(self.cache) == 24:
            s.live -= len(self.cache.popitem(last=False)[0])
            s.evictions += 1
        self.cache[key] = value
        s.inserts += 1
        s.live += n
        s.peak = max(s.peak, s.live)
        return value


class Tickets(Direct):
    """A repeated hint can authorize a copy. Only exact bytes authorize reuse."""

    def __init__(self, kernel):
        super().__init__(kernel)
        self.cache = OrderedDict()
        self.tickets = array("q", [0]) * 128
        self.dry = 0

    def one(self, data, start, stop):
        n = stop - start
        if not 32 <= n <= 256:
            return super().one(data, start, stop)
        if self.dry < 0:
            self.dry += 1
            return super().one(data, start, stop)

        s = self.counts
        s.probes += 1
        step = n // 4
        i = start + step // 2
        a, b, c, d = data[i], data[i + step], data[i + 2 * step], data[i + 3 * step]
        tag = n << 32 | a << 24 | b << 16 | c << 8 | d
        entry = self.cache.get(tag)
        if entry is not None:
            s.compared += n
            if data.startswith(entry[0], start, stop):
                s.hits += 1
                self.cache.move_to_end(tag)
                self.dry = 0
                return entry[1]

        value = super().one(data, start, stop)
        self.dry += 1
        if self.dry == 128:
            self.dry = -384
            s.pauses += 1

        slot = (n + a + 3 * b + 5 * c + 7 * d) & 127
        if entry is not None:
            # A shared tag was ambiguous. Give the slot eight misses off.
            del self.cache[tag]
            s.live -= n
            s.clashes += 1
            self.tickets[slot] = -8
        else:
            prior = self.tickets[slot]
            if prior < 0:
                self.tickets[slot] = prior + 1
            elif prior != tag:
                self.tickets[slot] = tag
            else:
                self.tickets[slot] = 0
                if len(self.cache) == 16:
                    s.live -= len(self.cache.popitem(last=False)[1][0])
                    s.evictions += 1
                key = data[start:stop]
                self.cache[tag] = key, value
                if key is not data:
                    s.copied += n
                s.inserts += 1
                s.live += n
                s.peak = max(s.peak, s.live)
        return value


def layout(data, start, stop):
    """Maximum column reached by a line, with eight-column tab stops."""
    col = widest = 0
    for i in range(start, stop):
        x = data[i]
        if x == 10:
            widest = max(widest, col)
            col = 0
        elif x == 9:
            col += 8 - col % 8
        else:
            col += 1
    return max(widest, col)


def contrast(data, start, stop):
    """Sum of absolute horizontal differences along a grayscale scanline."""
    if start == stop:
        return 0
    last = data[start]
    total = 0
    for i in range(start + 1, stop):
        x = data[i]
        total += abs(x - last)
        last = x
    return total


def stock(data, start, stop):
    """Minimum starting inventory for a sequence of changes biased by 128."""
    balance = lowest = 0
    for i in range(start, stop):
        balance += data[i] - 128
        if balance < lowest:
            lowest = balance
    return -lowest


def frames(mode, text):
    rng = Random(1)
    rows, width = 4096, 128
    packed = rng.randbytes(rows * width)
    if text:
        alphabet = b" abcdefghijklmnopqrstuvwxyz\t\n"
        packed = packed.translate(bytes(alphabet[i % len(alphabet)] for i in range(256)))
    if mode == "clash":
        packed = b"".join(b"x" * 126 + i.to_bytes(2, "big") for i in range(rows))

    for frame in range(64):
        base = 32 * frame
        if mode in ("mixed", "focus"):
            # A recurring selection changes halfway through. The rest are new.
            recurring, fresh = (8, 24) if mode == "mixed" else (12, 4)
            picks = list(range(base, base + fresh))
            hot = 3000 + recurring * (frame // 32)
            picks.extend(range(hot, hot + recurring))
            rng.shuffle(picks)
        elif mode == "pairs":
            picks = [base + j // 2 for j in range(32)]
        else:
            picks = range(base, base + 32)

        shift = (173 * frame + 7) % rows
        cut = width * shift
        data = packed[cut:] + packed[:cut]
        requests = []
        for j, row in enumerate(picks):
            i = width * ((row - shift) % rows)
            requests.append((base + j, i, i + width))
        yield data, requests


def demonstrate(kernel, mode):
    direct, full, tickets = Direct(kernel), FullKeys(kernel), Tickets(kernel)
    requested = 0
    for data, requests in frames(mode, kernel is layout):
        requested += len(requests)
        expected = direct.run(data, requests)
        for trial in (full, tickets):
            result = trial.run(data, requests)
            assert result == expected
            assert all(type(value) is int for _, value in result)
    print(kernel.__name__, mode)
    for trial in (direct, full, tickets):
        s = trial.counts
        assert s.calls + s.hits == requested
        assert s.visits == s.calls * 128
        print(type(trial).__name__, s)


if __name__ == "__main__":
    for fn in (layout, contrast, stock):
        demonstrate(fn, "mixed")
        demonstrate(fn, "focus")
    for pattern in ("cold", "clash", "pairs"):
        demonstrate(contrast, pattern)
