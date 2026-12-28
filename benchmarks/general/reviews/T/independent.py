"""Exact memoization of range reductions. Run alone or with the reviewed module."""

from array import array
from collections import OrderedDict
from dataclasses import dataclass
from itertools import combinations
from random import Random
import sys


def power(data, start, stop):
    """Integer mean-square level of unsigned 8-bit PCM centered on 128."""
    total = 0
    for i in range(start, stop):
        x = data[i] - 128
        total += x * x
    return total // max(1, stop - start)


@dataclass
class Work:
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
    extra_reads: int = 0
    spill_writes: int = 0
    spill_hits: int = 0


def slot(weight, fold):
    return (weight ^ (weight >> 7) if fold else weight) & 127


class Ranges:
    """Immediate admission or delayed admission with one or two slot choices."""

    def __init__(self, kernel, policy="spill"):
        self.kernel = kernel
        self.counts = Work()
        self.cache = OrderedDict()
        self.words = None if policy == "now" else array("q", [0]) * 128
        self.fold = policy == "fold"
        self.spill = policy == "spill"
        self.dry = 0

    def run(self, data, requests):
        return [(t, self.one(data, a, b)) for t, a, b in requests]

    def evaluate(self, data, a, b):
        self.counts.calls += 1
        self.counts.visits += b - a
        return self.kernel(data, a, b)

    def one(self, data, a, b):
        n = b - a
        if not 32 <= n <= 256:
            return self.evaluate(data, a, b)
        if self.dry < 0:
            self.dry += 1
            return self.evaluate(data, a, b)

        w = self.counts
        w.probes += 1
        stride = n // 4
        first = a + stride // 2
        x, y = data[first], data[first + stride]
        z, u = data[first + 2 * stride], data[first + 3 * stride]
        tag = (((n * 256 + x) * 256 + y) * 256 + z) * 256 + u
        old = self.cache.get(tag)
        if old is not None:
            w.compared += n
            if data.startswith(old[0], a, b):
                w.hits += 1
                self.cache.move_to_end(tag)
                self.dry = 0
                return old[1]
            self.cache.pop(tag)
            w.clashes += 1
            w.live -= n

        value = self.evaluate(data, a, b)
        if self.words is not None:
            self.dry += 1
            if self.dry == 128:
                w.pauses += 1
                self.dry = -384
            weight = n + x + 3 * y + 5 * z + 7 * u
            i = slot(weight, self.fold)
            if old is not None:
                self.words[i] = -8
                return value
            pending = self.words[i]
            if self.spill and pending >= 0 and pending != tag:
                # Look even when the primary was cleared by another admission.
                other = slot(weight, True)
                if other != i:
                    w.extra_reads += 1
                    alt = self.words[other]
                    if alt == tag:
                        w.spill_hits += 1
                        i, pending = other, alt
                    elif pending and alt == 0:
                        w.spill_writes += 1
                        i, pending = other, alt
            if pending != tag:
                self.words[i] = pending + 1 if pending < 0 else tag
                return value
            self.words[i] = 0

        if len(self.cache) == 16:
            _, (stale, _) = self.cache.popitem(last=False)
            w.live -= len(stale)
            w.evictions += 1
        key = data[a:b]
        self.cache[tag] = key, value
        w.inserts += 1
        w.live += n
        w.peak = max(w.peak, w.live)
        if key is not data:
            w.copied += n
        return value


def batches(kind):
    rng = Random(2)
    row = bytes([120]) * 128
    # Reverse changes a sampled byte. Clash changes an unsampled byte.
    reverse = row[:16] + bytes([249]) + row[17:]
    clash = b"\0" + row[1:]
    levels = [bytes([i]) * 128 for i in range(120, 136)]
    hot = [rng.randbytes(128) for _ in range(16)]
    for f in range(64):
        buf = bytearray(256 * 128)
        requests = []
        for j in range(32):
            if kind == "mixed":
                block = hot[j // 4 + 8 * (f // 32)] if j % 4 == 0 else rng.randbytes(128)
            elif kind == "levels":
                block = levels[j // 4 + 8 * (f % 2)] if j % 4 == 0 else rng.randbytes(128)
            elif kind == "pairs":
                if j % 2 == 0:
                    block = rng.randbytes(128)
            elif kind == "reverse":
                block = row if j % 2 == 0 else reverse
            elif kind == "clash":
                block = row if j % 2 == 0 else clash
            else:
                block = rng.randbytes(128)
            a = ((17 * j + 13 * f + 1) % 256) * 128
            buf[a:a + 128] = block
            requests.append(((j + f) % 7 - 3, a, a + 128))
        yield bytes(buf), requests


def boundaries():
    yield b"", []
    yield b"", [(7, 0, 0)]
    for n in (0, 1, 31, 32, 33, 63, 127, 128, 255, 256, 257):
        block = bytes(i % 256 for i in range(n))
        for pad in (0, 3, 4, 7):
            end = n + pad
            data = b"p" * pad + block + b"x"
            yield data, [(5, pad, end)] * 3 + [(5, 0, end), (-9, pad + 1, end + 1)]
        yield block, [(1, 0, n), (2, 0, n)]


def compare(stream, target, kernel=power):
    engines = {p: Ranges(kernel, p) for p in ("now", "plain", "fold", "spill")}
    if target is not None:
        engines["full"] = target.FullKeys(kernel)
        engines["original"] = target.Tickets(kernel)
    saved = []
    requests_seen = visits = 0
    for data, requests in stream:
        want = [(t, kernel(data, a, b)) for t, a, b in requests]
        requests_seen += len(requests)
        visits += sum(b - a for _, a, b in requests)
        for name, engine in engines.items():
            answer = engine.run(data, requests)
            assert answer == want, name
            saved.append((answer, want))
            c = engine.counts
            assert c.calls + c.hits == requests_seen
            assert c.inserts - c.clashes - c.evictions == len(engine.cache)
            assert c.live <= c.peak <= 256 * (24 if name == "full" else 16)
        if target is not None:
            for field, value in vars(engines["original"].counts).items():
                assert getattr(engines["plain"].counts, field) == value
    stats = {name: obj.counts for name, obj in engines.items()}
    del engine, engines
    assert all(saved_reply == want for saved_reply, want in saved)
    return requests_seen, visits, stats


def level_pairs():
    # Distinct constant blocks always have distinct full tags.
    counts = [0] * 4
    weights = [128 + 16 * x for x in range(256)]
    for a, b in combinations(weights, 2):
        raw = slot(a, False) == slot(b, False)
        folded = slot(a, True) == slot(b, True)
        counts[2 * raw + folded] += 1
    return counts


def main(target=None):
    n, _, _ = compare(boundaries(), target)
    def signed(data, a, b):
        return sum((i - a + 1) * (data[i] - 128) for i in range(a, b))
    compare(boundaries(), target, signed)
    print("boundary requests per kernel", n)
    print("constant pairs: neither, folded only, plain only, both", level_pairs())

    # A spill can itself be displaced before the next request.
    data = b"".join(bytes([x]) * 128 for x in (128, 120, 121, 120, 120))
    requests = [(0, a, a + 128) for a in range(0, len(data), 128)]
    _, _, small = compare([(data, requests)], target)
    assert small["plain"].calls == 4 and small["spill"].calls == 5
    print("displacement calls", {k: v.calls for k, v in small.items()})

    print("case method", *vars(Work()))
    for kind in ("mixed", "levels", "pairs", "cold", "reverse", "clash"):
        n, visits, stats = compare(batches(kind), target)
        assert (n, visits) == (2048, 262144)
        for name, w in stats.items():
            assert w.visits == 128 * w.calls
            assert w.live == 128 * (w.inserts - w.evictions - w.clashes)
            print(kind, name, *(getattr(w, key, 0) for key in vars(Work())))


if __name__ == "__main__":
    reviewed = None
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        import experiment as reviewed
    main(reviewed)
