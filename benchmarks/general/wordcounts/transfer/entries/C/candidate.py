"""Maintain vocabulary ranks by cancelling matching delimiter-led fragments."""

from bisect import bisect_left, insort
from collections import Counter


_WORD = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz0123456789"


def _marker(document):
    sample = document[:8192]
    freq = Counter(sample.translate(None, _WORD))
    goal = len(sample) // 512
    choices = (c for c in freq if freq[c] >= goal // 4)
    byte = min(choices, key=lambda c: abs(freq[c] - goal), default=None)
    if byte is None:
        return None
    delimiter = bytes((byte,))
    if freq[byte] <= 4 * goal:
        return delimiter

    # A space may appear after every word. Extend a common separator by
    # some following bytes to get fewer, larger fragments.
    for start in (len(sample) // 3, 0):
        i = sample.find(delimiter, start)
        if i < 0:
            continue
        for width in (2, 3, 4, 5, 6, 8, 12, 16, 32, 64, 128):
            marker = sample[i:i + width]
            hits = sample.count(marker)
            if hits < goal // 4:
                break
            if hits <= 4 * goal:
                return marker
    return None


def _split(document, marker):
    limit = len(document) // 64
    parts = document.split(marker, limit)
    if len(parts) < 3 or len(parts) > limit:
        return None
    head = parts.pop(0)
    return head, Counter(parts)


def _excess(left, right, marker, budget):
    # Each counted fragment INCLUDES its leading marker. Only the head
    # can lack one. Reinsert complete markers even if they contain letters.
    head, parts = left
    other_head, other = right
    if head == other_head:
        head = b""
    budget -= len(head)
    if budget < 0:
        return None
    pieces = [head]
    for part, count in parts.items():
        copies = count - other.get(part, 0)
        if copies > 0:
            budget -= copies * (len(marker) + len(part))
            if budget < 0:
                return None
            pieces.extend([part] * copies)
    return marker.join(pieces)


def _patch(old, new, index):
    budget = len(new) // 2
    if min(len(old), len(new)) < 4096 or abs(len(new) - len(old)) > budget:
        return None
    if index is None:
        # These sample matches only decide whether to try indexing.
        a = len(old) // 3
        if old[a:a+64] not in new and old[2*a:2*a+64] not in new:
            return None
        marker = _marker(old)
        if marker is None:
            return None
        before = _split(old, marker)
        if before is None:
            return None
    else:
        marker, before = index

    after = _split(new, marker)
    if after is None:
        return None
    removed = _excess(before, after, marker, budget)
    if removed is None:
        return None
    added = _excess(after, before, marker, budget - len(removed))
    if added is None:
        return None
    return (marker, after), removed, added


def make(vocabulary, k):
    ids = {token: i for i, token in enumerate(vocabulary)}
    bits = (len(ids) - 1).bit_length()
    mask = (1 << bits) - 1
    breaks = bytes(range(256)).translate(None, _WORD)
    table = bytes.maketrans(breaks, b" " * len(breaks))
    previous = index = answer = None
    counts, order = {}, []

    def extract(data):
        words = data.translate(table).split()
        result = Counter(map(ids.get, words))
        result.pop(None, None)
        return result

    def rank(document):
        nonlocal previous, index, answer, counts, order
        if previous == document:
            return answer

        patch = None if previous is None else _patch(previous, document, index)
        previous = document
        if patch is None:
            index = None
            fresh = extract(document)
            # Only positive counts are stored, so exact dictionary equality
            # suffices even if the file was reordered or reformatted.
            if answer is not None and dict.__eq__(counts, fresh):
                return answer
            counts = fresh
            rebuild = True
        else:
            index, removed, added = patch
            if not removed and not added:
                return answer
            delta = extract(added)
            delta.subtract(extract(removed))
            changes = [(i, d) for i, d in delta.items() if d]
            rebuild = len(changes) > 16
            cutoff = order[k-1] if len(order) >= k else 0
            refresh = False
            for i, d in changes:
                old = counts.get(i, 0)
                new = old + d
                if new:
                    counts[i] = new
                else:
                    del counts[i]
                if not rebuild:
                    prior, key = i - (old << bits), i - (new << bits)
                    if old:
                        order.pop(bisect_left(order, prior))
                    if new:
                        insort(order, key)
                    if prior <= cutoff or key <= cutoff:
                        refresh = True
            if not rebuild and not refresh:
                return answer

        # Positive scores have negative packed keys. Their low bits hold IDs.
        if rebuild:
            order = sorted(i - (count << bits) for i, count in counts.items())
        result = [key & mask for key in order[:k]]
        if len(result) < k:
            for i in range(k):
                if i not in counts:
                    result.append(i)
                    if len(result) == k:
                        break
        answer = tuple(result)
        return answer

    return rank
