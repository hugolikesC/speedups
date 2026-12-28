"""Rank vocabulary IDs in complete byte snapshots."""

from bisect import bisect_left, insort
from collections import Counter
import re


def _marker(document):
    """Pick a short recurring string ending in a separator near a target density."""
    start = max(0, (len(document) - 4096) // 2)
    sample = document[start:start + 4096]
    size = len(sample)
    target = max(8, size // 256)
    separator = re.compile(rb"\W").search
    backup = None
    # Only the density estimate uses a sample. All matches below are exact.
    for eighth in (4, 2, 6, 1, 7):
        pos = size * eighth // 8
        end = separator(sample, pos, pos + 128)
        if end is None:
            continue
        stop = end.end()
        for width in (1, 2, 3, 4, 8, 32, 128):
            anchor = sample[stop - width:stop]
            count = sample.count(anchor)
            if target // 4 <= count <= size // 72:
                backup = anchor
            if count < target // 2:
                break
            if count <= 2 * target:
                return anchor
    return backup


def _partition(document, anchor):
    """Keep a bag of complete pieces and a separate, unterminated tail."""
    cap = len(document) // 64 + 2
    pieces = document.split(anchor, cap)
    if len(pieces) <= 2 or len(pieces) > cap:
        return None
    tail = pieces.pop()
    return Counter(pieces), tail


def _residuals(old, new, anchor, budget):
    """Cancel equal pieces with multiplicity and reconstruct only the surplus."""
    before, left = old
    after, right = new
    if left == right:
        left = right = b""
    budget -= len(left) + len(right)
    if budget < 0:
        return None
    removed = []
    added = []
    width = len(anchor)
    for piece, n in after.items():
        d = n - before.get(piece, 0)
        if d:
            budget -= abs(d) * (len(piece) + width)
            if budget < 0:
                return None
            if d > 0:
                added.extend([piece] * d)
            else:
                removed.extend([piece] * -d)
    for piece, n in before.items():
        if piece not in after:
            budget -= n * (len(piece) + width)
            if budget < 0:
                return None
            removed.extend([piece] * n)

    # Each complete piece gets its anchor back, including any token bytes in it.
    removed.append(left)
    added.append(right)
    return anchor.join(removed), anchor.join(added)


def _apply(scores, order, changes, stride):
    """Maintain sorted negative keys for just the positive counts."""
    patch = len(changes) <= min(64, len(order) // 4)
    for i, change in changes.items():
        old = scores.get(i, i)
        new = old - stride * change
        if patch and old < 0:
            order.pop(bisect_left(order, old))
        if new < 0:
            scores[i] = new
            if patch:
                insort(order, new)
        else:
            del scores[i]
    return order if patch else sorted(scores.values())


def _top(scores, order, stride, k):
    ids = [key % stride for key in order[:k]]
    if len(ids) < k:
        for i in range(k):
            if i not in scores:
                ids.append(i)
                if len(ids) == k:
                    break
    return tuple(ids)


def make(vocabulary, k):
    """Construct one independent stream, initially without a snapshot."""
    stride = len(vocabulary)
    index = {word: i for i, word in enumerate(vocabulary)}
    runs = re.compile(rb"\w+").findall

    def frequencies(text):
        # Even a run beginning with a digit is taken whole. Such a byte
        # string cannot be present in the vocabulary.
        counts = Counter(runs(text))
        if len(counts) > stride:
            return {i: n for word, i in index.items() if (n := counts.get(word))}
        return {i: n for word, n in counts.items() if (i := index.get(word)) is not None}

    previous = anchor = blocks = None
    scores = {}
    order = []
    answer = ()

    def rank(document):
        nonlocal previous, anchor, blocks, scores, order, answer
        if document == previous:
            return answer

        delta = current = None
        size = len(document)
        if (previous is not None and min(len(previous), size) >= 1024
                and size <= 2 * len(previous) and len(previous) <= 2 * size):
            if blocks is None:
                anchor = _marker(previous)
                if anchor is not None:
                    blocks = _partition(previous, anchor)
            if blocks is not None:
                current = _partition(document, anchor)
                if current is not None:
                    delta = _residuals(blocks, current, anchor, size * 2 // 3)

        previous = document
        blocks = current
        if delta is None:
            scores = {i: i - n * stride for i, n in frequencies(document).items()}
            order = sorted(scores.values())
        else:
            removed, added = delta
            if not removed and not added:
                return answer
            changes = frequencies(added)
            for i, n in frequencies(removed).items():
                difference = changes.get(i, 0) - n
                if difference:
                    changes[i] = difference
                else:
                    del changes[i]
            if not changes:
                return answer
            order = _apply(scores, order, changes, stride)

        answer = _top(scores, order, stride, k)
        return answer

    return rank
