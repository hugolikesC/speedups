"""Cold starts, equal outputs and logical work counts for pure byte spans."""

# Frozen reference. Only the measurement harness and applications are omitted.
from collections import OrderedDict
from dataclasses import dataclass
from functools import lru_cache
from random import Random
from struct import Struct


BANK_SIZE = 31
CAPACITY = 2 * BANK_SIZE
MIN_KEY, MAX_KEY = 64, 8192
MISS_LIMIT, BYPASS = 16, 64
word = Struct("<Q").unpack_from


def direct(fn, source, spans):
    return [fn(source[left:right]) for left, right in spans]


@dataclass(slots=True)
class Meter:
    probes: int = 0
    reads: int = 0
    checks: int = 0
    check_bytes: int = 0
    same_position: int = 0
    promoted: int = 0
    installed: int = 0
    evicted: int = 0
    oldest: int = 0
    rotations: int = 0
    paused: int = 0
    live_bytes: int = 0
    peak_bytes: int = 0


def reuse(fn, meter=None, *, rotate=True):
    """Replace direct(fn, source, spans) with run(source, spans) for pure fn."""
    protected, trial = OrderedDict(), OrderedDict()
    banks = protected, trial
    shifts = [0] * 64
    misses = skip = 0

    def insert(bank, tag, entry):
        old = bank.pop(tag, None)
        if old is None and len(bank) == BANK_SIZE:
            _, old = bank.popitem(last=False)
            if meter:
                meter.oldest += 1
        if meter:
            if old is not None:
                meter.evicted += 1
                meter.live_bytes -= len(old[2])
            meter.peak_bytes = max(meter.peak_bytes, meter.live_bytes)
        bank[tag] = entry

    def run(source, spans):
        nonlocal misses, skip
        batch = object()  # identity without keeping the source alive
        out = []
        for left, right in spans:
            n = right - left
            if not MIN_KEY <= n <= MAX_KEY:
                out.append(fn(source[left:right]))
                continue
            if skip:
                skip -= 1
                if meter:
                    meter.paused += 1
                out.append(fn(source[left:right]))
                continue

            # Read two interior words without slicing. Tags only locate candidates.
            q = (n - 8) // 3
            shift = shifts[n & 63]
            tag = (n, word(source, left + q + shift)[0],
                   word(source, right - q - 8 + shift)[0])
            rejected = False
            if meter:
                meter.probes += 1
            for bank in banks:
                entry = bank.get(tag)
                if meter:
                    meter.reads += 1
                if entry is None:
                    continue
                if entry[0] is batch and entry[1] == left:
                    if meter:
                        meter.same_position += 1
                else:
                    if meter:
                        meter.checks += 1
                        meter.check_bytes += n
                    if not source.startswith(entry[2], left, right):
                        rejected = True
                        continue
                    entry[0], entry[1] = batch, left
                if bank is trial:
                    del trial[tag]
                    insert(protected, tag, entry)
                    if meter:
                        meter.promoted += 1
                else:
                    protected.move_to_end(tag)
                out.append(entry[3])
                misses = 0
                break
            else:
                if rejected and rotate:
                    # Change the next probe, without sweeping or rekeying old entries.
                    shifts[n & 63] = (shift + 8) % 24
                    if meter:
                        meter.rotations += 1
                key = source[left:right]
                result = fn(key)
                out.append(result)
                if meter:
                    meter.installed += 1
                    meter.live_bytes += n
                insert(trial, tag, [batch, left, key, result])
                misses += 1
                if misses == MISS_LIMIT:
                    misses, skip = 0, BYPASS
        return out

    return run


@dataclass(slots=True)
class ViewWork:
    reads: int = 0
    promoted: int = 0
    evicted: int = 0
    peak: int = 0


def view_lru(fn, m, segmented=False):
    """Hash a temporary view once, retain only exact bytes, reuse stored keys."""
    hot = OrderedDict()
    cold = OrderedDict() if segmented else hot
    banks = (hot, cold) if segmented else (hot,)
    capacity = BANK_SIZE if segmented else CAPACITY

    def insert(bank, pair):
        if len(bank) == capacity:
            bank.popitem(last=False)
            m.evicted += 1
        bank[pair[0]] = pair

    def run(source, spans):
        view = memoryview(source)
        out = []
        for l, r in spans:
            if not MIN_KEY <= r - l <= MAX_KEY:
                out.append(fn(source[l:r]))
                continue
            probe = view[l:r]
            for bank in banks:
                m.reads += 1
                found = bank.get(probe)
                if found is not None:
                    if bank is hot:
                        hot.move_to_end(found[0])
                    else:
                        del cold[found[0]]
                        insert(hot, found)
                        m.promoted += 1
                    break
            else:
                key = source[l:r]
                found = (key, fn(key))
                insert(cold, found)
                m.peak = max(m.peak, len(hot) + (len(cold) if segmented else 0))
            out.append(found[1])
        return out

    return run


@dataclass(slots=True, eq=False)
class Leaf:
    batch: object
    start: int
    key: bytes
    value: object


@dataclass(slots=True)
class Work:
    probes: int = 0
    edges: int = 0
    same: int = 0
    checks: int = 0
    split: int = 0
    windows: int = 0
    window_bytes: int = 0
    replaced: int = 0
    evicted: int = 0
    retraced: int = 0
    collapsed: int = 0
    peak: int = 0
    peak_nodes: int = 0


def distinguish(key, source, left, m):
    # The remaining interval always contains at least one unequal byte.
    lo, hi = 0, len(key)
    view = memoryview(key)
    while hi - lo > 8:
        mid = (lo + hi) // 2
        m.windows += 1
        m.window_bytes += mid - lo
        if source.startswith(view[lo:mid], left + lo, left + mid):
            lo = mid
        else:
            hi = mid
    return min(lo, len(key) - 8)


def split_cache(fn, m, limit=8):
    """An exact LRU with a bounded discriminating-word tree under each tag."""
    roots = {}
    order = OrderedDict()

    def evict():
        victim, code = order.popitem(last=False)
        m.evicted += 1
        table = roots
        node = table[code]
        while type(node) is tuple:
            parent, label = table, code
            offset, table = node
            code = word(victim.key, offset)[0]
            node = table[code]
            m.retraced += 1
        assert node is victim
        del table[code]
        if table is not roots and len(table) == 1:
            parent[label] = next(iter(table.values()))
            m.collapsed += 1

    def run(source, spans):
        batch = object()
        out = []
        for left, right in spans:
            n = right - left
            if not MIN_KEY <= n <= MAX_KEY:
                out.append(fn(source[left:right]))
                continue
            m.probes += 1
            q = (n - 8) // 3
            tag = (n, word(source, left + q)[0], word(source, right - q - 8)[0])
            table, code, depth = roots, tag, 0
            node = table.get(code)
            while type(node) is tuple:
                offset, table = node
                code = word(source, left + offset)[0]
                node = table.get(code)
                m.edges += 1
                depth += 1
            if node is not None:
                match = node.batch is batch and node.start == left
                if match:
                    m.same += 1
                else:
                    m.checks += 1
                    match = source.startswith(node.key, left, right)
                if match:
                    node.batch, node.start = batch, left
                    order.move_to_end(node)
                    out.append(node.value)
                    continue

            key = source[left:right]
            fresh = Leaf(batch, left, key, fn(key))
            if node is not None and depth < limit:
                pos = distinguish(node.key, source, left, m)
                a, b = word(node.key, pos)[0], word(key, pos)[0]
                assert a != b
                table[code] = (pos, {a: node, b: fresh})
                m.split += 1
            else:
                if node is not None:
                    del order[node]
                    m.replaced += 1
                table[code] = fresh
            order[fresh] = tag
            if len(order) > CAPACITY:
                evict()
            m.peak = max(m.peak, len(order))
            m.peak_nodes = max(m.peak_nodes, m.split - m.collapsed)
            out.append(fresh.value)
        return out

    return run


# New application: trim fully transparent margins in 32 x 32 alpha tiles.
def crop(tile):
    x0 = y0 = 32
    x1 = y1 = -1
    for i, alpha in enumerate(tile):
        if alpha:
            y, x = divmod(i, 32)
            if x < x0:
                x0 = x
            if x > x1:
                x1 = x
            if y < y0:
                y0 = y
            if y > y1:
                y1 = y
    return None if x1 < 0 else (x0, y0, x1 + 1, y1 + 1)


def cases(seed):
    draw = Random(seed).random

    def pick(k):
        return int(draw() * k)

    def icon(small=False):
        if small:
            x, y, w, h = 9 + pick(7), 13 + pick(3), 6 + pick(5), 3 + pick(3)
        else:
            x, y, w, h = pick(7), pick(7), 22 + pick(4), 22 + pick(4)
        tile = bytearray(1024)
        for j in range(y, y + h):
            for i in range(x, x + w):
                tile[32 * j + i] = 1 + pick(255)
        return bytes(tile)

    def page(items):
        # Distinct positions, proper slices, no retained source required.
        return b"!" + b"".join(items), [(1 + i * 1024, 1 + (i + 1) * 1024)
                                          for i in range(len(items))]

    hot = [icon() for _ in range(12)]
    yield "atlas", [page([hot[pick(12)] for _ in range(7)] + [icon()])
                    for _ in range(24)]
    for name, small, count in (("badges", True, 24), ("wide", False, 48)):
        tiles = [icon(small) for _ in range(count)]
        yield name, [page(tiles[i:i + 8]) for _ in range(192 // count)
                     for i in range(0, count, 8)]
    yield "scan", [page([hot[i % 10]] * 2 + [icon() for _ in range(7)])
                   for i in range(30)]

    # Each new singleton follows the zero edges of all earlier split words.
    chain = [bytes(1024)]
    for k in (*range(40), *range(48, 80), *range(96, 119)):
        tile = bytearray(1024)
        tile[8 * k + pick(8)] = 1 + pick(255)
        chain.append(bytes(tile))
    yield "chain", [page(chain[i:i + 8]) for i in range(0, len(chain), 8)]
    yield "needles", [page(chain[i:i + 8]) for _ in range(8)
                      for i in range(0, 24, 8)]


class Count:
    def __init__(self, fn):
        self.fn = fn
        self.calls = 0

    def __call__(self, key):
        self.calls += 1
        return self.fn(key)


def methods(fn, old, new, flat, view, segmented):
    fs = [Count(fn) for _ in range(6)]
    eager = lru_cache(maxsize=CAPACITY)(fs[0])
    return fs, [lambda buf, pairs: direct(eager, buf, pairs), view_lru(fs[1], view),
                reuse(fs[2], old), split_cache(fs[3], flat, 0),
                split_cache(fs[4], new), view_lru(fs[5], segmented, True)]


def compare(seed, name, batches, fn=crop):
    old, new, flat = Meter(), Work(), Work()
    view, segmented = ViewWork(), ViewWork()
    fs, runs = methods(fn, old, new, flat, view, segmented)
    saved = []
    for buf, pairs in batches:
        expected = direct(fn, buf, pairs)
        replies = [run(buf, iter(pairs)) for run in runs]
        assert all(reply == expected for reply in replies)
        saved.append((expected, replies))
    del runs
    assert all(reply == expected for expected, replies in saved for reply in replies)
    if fn is not crop:
        return
    n = sum(len(pairs) for _, pairs in batches)
    calls = [f.calls for f in fs]
    assert calls[0] == calls[1]
    assert view.reads == n and view.peak <= CAPACITY
    assert segmented.reads == n + calls[5] + segmented.promoted
    assert segmented.peak <= CAPACITY
    assert old.installed + old.paused == calls[2]
    assert old.probes + old.paused == n
    for work, misses in ((flat, calls[3]), (new, calls[4])):
        assert work.probes == n and work.peak <= CAPACITY
        assert work.split + n - misses == work.checks + work.same - work.replaced
        assert work.edges <= 8 * n and work.retraced <= 8 * work.evicted
        assert work.window_bytes == 1016 * work.split
        assert work.peak_nodes < CAPACITY
    print(seed, name, len(batches), n, *calls)
    print(" view", view, "segmented", segmented)
    print(" original", old)
    print(" no split", flat)
    print(" adaptive", new)


def checks():
    # Returning each exact tile exposes errors hidden by identical crop boxes.
    buf = bytes(range(256)) * 40
    spans = [(i, i + w) for w in (0, 1, 63, 64, 65, 127, 129, 8192, 8193)
             for i in (0, 5, 256, 5, 5, 32)]
    compare(0, "edges", [(b"", []), (buf, spans), (buf[::-1], spans)], bytes)
    # Many equal tags, odd lengths, both root and internal eviction.
    jobs = []
    for n in (65, 127, 511, 1025):
        for i in range(80):
            raw = bytes(n - 1) + bytes([i])
            jobs.append((raw, [(0, n), (0, 0), (0, n)]))
    compare(0, "aliases", jobs, bytes)
    for seed in (811, 1217):
        for name, data in cases(seed):
            compare(seed, name, data)
            compare(seed, name, data, bytes)
    print("OK")


if __name__ == "__main__":
    print("seed case batches direct slice-LRU view-LRU original no-split adaptive segmented")
    checks()
