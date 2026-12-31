"""Count overlapping byte words using periodic, sparse or packed indexes."""

from bisect import bisect_left
from collections import defaultdict
from functools import partial


def _separate(word):
    """Check that no nonempty proper prefix is also a suffix."""
    i = word.find(word[0], 1)
    while i >= 0:
        if word.startswith(word[i:]):
            return False
        i = word.find(word[0], i + 1)
    return True


def _positions(data, word, left, right, cap):
    hits = []
    while (left := data.find(word, left, right)) >= 0:
        if len(hits) == cap:
            return None
        hits.append(left)
        left += 1
    return hits


def _period_rank(hits, period):
    if len(hits) == 1:
        shift = period - 1 - hits[0]
        return lambda end: (end + shift) // period
    return lambda end: end // period * len(hits) + bisect_left(hits, end % period)


class _ByteMasks(dict):
    """Build one packed bit per position, only for symbols that need it."""

    def __init__(self, data):
        self.lanes = tuple(data[i::8] for i in range(8))

    def __missing__(self, symbol):
        tag = bytes(symbol) + b"\x01" + bytes(255 - symbol)
        bits = 0
        for lane, part in enumerate(self.lanes):
            marks = part.translate(tag)
            bits |= int.from_bytes(marks, "little") << lane
        self[symbol] = bits
        return bits

    def matches(self, word):
        bits = self[word[0]]
        size = 1
        while size < len(word):
            step = min(size, len(word) - size)
            if word.startswith(word[:size], step):
                # The existing prefix and its shifted copy cover the extension.
                bits &= bits >> step
                size += step
            else:
                bits &= self[word[size]] >> size
                size += 1
        return bits


def _packed_rank(bits, n, queries):
    if queries <= 8:
        total = bits.bit_count()
        return lambda end: total - (bits >> end).bit_count()

    # Include a block even when the last possible endpoint is block-aligned.
    packed = bits.to_bytes(n // 8 + 1, "little")
    blocks = []
    total = 0
    for start in range(0, len(packed), 128):
        block = int.from_bytes(packed[start:start + 128], "little")
        total += block.bit_count()
        blocks.append((total, block))

    def rank(end):
        count, block = blocks[end >> 10]
        return count - (block >> (end & 1023)).bit_count()

    return rank


def solve(data, requests):
    if not requests or not data:
        return (0,) * len(requests)
    if len(requests) == 1:
        left, right, word = requests[0]
        if _separate(word):
            return (data.count(word, left, right),)

    answers = dict.fromkeys(requests, 0)
    groups = defaultdict(list)
    work = 0
    for query in answers:
        left, right, word = query
        span = right - left
        if span == len(word):
            answers[query] = int(data.startswith(word, left))
        elif span > len(word):
            groups[word].append(query)
            work += span

    n = len(data)
    period = 0
    if n >= 128 and work * 2 >= n:
        # Verify the whole proposed period. The overlap leaves space for
        # every possible word to cross a period boundary.
        p = data.find(data[:64], 1, 64 + n // 2)
        if p > 0 and data.startswith(data[p:]):
            period = p

    masks = None
    cap = 64 + n // 512
    for word, batch in groups.items():
        trim = len(word) - 1
        lo, hi, _ = batch[0]
        volume = hi - lo if len(batch) == 1 else sum(r - l for l, r, _ in batch)
        cyclic = 0 < period <= volume
        if cyclic:
            lo, hi = 0, period + trim
        else:
            if len(batch) > 1:
                lo = min(q[0] for q in batch)
                hi = max(q[1] for q in batch)
            if volume <= 2 * (hi - lo) and _separate(word):
                for q in batch:
                    answers[q] = data.count(word, q[0], q[1])
                continue
            if 4 * volume < hi - lo:
                # Try the windows alone before scanning large gaps.
                budget = cap
                for q in batch:
                    local = _positions(data, word, q[0], q[1], budget)
                    if local is None:
                        break
                    budget -= len(local)
                    answers[q] = len(local)
                else:
                    continue

        hits = _positions(data, word, lo, hi, cap)
        if hits is None:
            if masks is None:
                masks = _ByteMasks(data)
            rank = _packed_rank(masks.matches(word), n, len(batch))
        elif not hits:
            continue
        else:
            rank = _period_rank(hits, period) if cyclic else partial(bisect_left, hits)

        # Valid starts are in the half-open interval [left, right - trim).
        for q in batch:
            answers[q] = rank(q[1] - trim) - rank(q[0])

    if len(answers) == 1:
        return (answers[requests[0]],) * len(requests)
    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))
