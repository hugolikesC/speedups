"""Maintain a vocabulary ranking across complete byte snapshots."""

from bisect import bisect_left
from collections import Counter
import re


_runs = re.compile(rb"[A-Za-z_0-9]+").findall
_separator = re.compile(rb"[^A-Za-z_0-9]").search


def _shared(a, b):
    """Return disjoint equal edge lengths cut on the safe sides of separators."""
    if len(a) > len(b):
        a, b = b, a
    n = len(a)
    left = right = 0
    if b.startswith(a[:32]):
        if b.startswith(a):
            left = n
        else:
            left = 32
            block = (n - left) // 2
            while block >= 8:
                if b.startswith(a[left:left + block], left):
                    left += block
                block //= 2
    if n - left >= 32 and b.endswith(a[-32:]):
        if not left and b.endswith(a):
            right = n
        else:
            right = 32
            block = (n - left - right) // 2
            while block >= 8:
                if b.endswith(a[n - right - block:n - right], 0, len(b) - right):
                    right += block
                block //= 2

    # Keep a separator on each retained side. Expand across a long run.
    width = 16
    while left:
        start = max(0, left - width)
        sep = _separator(a, start, left)
        if sep:
            left = sep.end()
            break
        left = start
        width *= 2
    if right:
        sep = _separator(a, n - right)
        right = n - sep.start() if sep else 0
    return left, right


def _changes(old, new, left, right):
    before = _runs(old, left, len(old) - right)
    after = _runs(new, left, len(new) - right)
    # Coarse byte cuts usually include a few unchanged runs.
    while before and after and before[-1] == after[-1]:
        before.pop()
        after.pop()
    first = 0
    stop = min(len(before), len(after))
    while first < stop and before[first] == after[first]:
        first += 1
    if len(before) + len(after) - 2 * first > 48:
        delta = Counter(after[first:])
        delta.subtract(Counter(before[first:]))
        return delta
    delta = {}
    for word in before[first:]:
        delta[word] = delta.get(word, 0) - 1
    for word in after[first:]:
        delta[word] = delta.get(word, 0) + 1
    return delta


def _order(freq, vocab, ids, bits):
    if not freq:
        return []
    if ids is not None and len(freq) < len(vocab):
        keys = [i - (count << bits) for word, count in freq.items()
                if (i := ids.get(word)) is not None]
    else:
        keys = [i - (count << bits) for i, word in enumerate(vocab)
                if (count := freq.get(word))]
    keys.sort()
    return keys


def _repair(keys, freq, delta, ids, bits, k):
    """Update the histogram and return whether the first k IDs could change."""
    changed = False
    for word, diff in delta.items():
        if not diff:
            continue
        count = freq.get(word, 0)
        total = count + diff
        if total:
            freq[word] = total
        else:
            del freq[word]
        i = ids.get(word)
        if i is None:
            continue
        old = new = k
        key = i - (total << bits)
        if count:
            old = bisect_left(keys, i - (count << bits))
            # A score can change without moving its ID past a neighbor.
            if total and (old == 0 or keys[old - 1] < key) and (
                    old + 1 == len(keys) or key < keys[old + 1]):
                keys[old] = key
                continue
            keys.pop(old)
        if total:
            new = bisect_left(keys, key)
            keys.insert(new, key)
        if old != new and (old < k or new < k):
            changed = True
    return changed


def make(vocabulary, k):
    bits = (len(vocabulary) - 1).bit_length()
    mask = (1 << bits) - 1
    previous = ids = freq = keys = reply = None

    def rank(document):
        nonlocal previous, ids, freq, keys, reply
        if document == previous:
            return reply
        delta = None
        if previous is not None and min(len(previous), len(document)) >= 192:
            left, right = _shared(previous, document)
            edited = len(previous) + len(document) - 2 * (left + right)
            if 2 * edited <= len(document):
                delta = _changes(previous, document, left, right)

        if delta is None:
            freq = Counter(_runs(document))
            # Defer the inverse vocabulary until a later snapshot needs it.
            if ids is None and previous is not None and 0 < len(freq) < len(vocabulary):
                ids = dict(zip(vocabulary, range(len(vocabulary))))
            keys = _order(freq, vocabulary, ids, bits)
        elif not delta:
            previous = document
            return reply
        else:
            if ids is None:
                ids = dict(zip(vocabulary, range(len(vocabulary))))
            if len(delta) > 32:
                # Limit list shifts under broad changes.
                for word, diff in delta.items():
                    freq[word] += diff
                    if not freq[word]:
                        del freq[word]
                keys = _order(freq, vocabulary, ids, bits)
            elif not _repair(keys, freq, delta, ids, bits, k):
                previous = document
                return reply
        previous = document
        if not keys:
            reply = tuple(range(k))
            return reply
        result = [key & mask for key in keys[:k]]
        if len(result) < k:
            for i in range(k):
                if vocabulary[i] not in freq:
                    result.append(i)
                    if len(result) == k:
                        break
        reply = tuple(result)
        return reply

    return rank
