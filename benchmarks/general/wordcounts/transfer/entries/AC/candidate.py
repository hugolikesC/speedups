"""Incremental vocabulary ranking over complete byte snapshots."""

from collections import Counter
import re


def _window(old, new, separator):
    """Exclude verified common ends. Stop refining at a small byte span."""
    limit = min(len(old), len(new))
    view = memoryview(old)
    left = tail = 0
    if limit >= 128 and new.startswith(view[:128]):
        left, high = 128, limit
        while high - left > 64:
            mid = (left + high) // 2
            if new.startswith(view[left:mid], left):
                left = mid
            else:
                high = mid
        # Retreat inside the common prefix to a separator, even in a long run.
        stop, span = left, 64
        while stop:
            start = max(0, stop - span)
            match = separator(old, start, stop)
            if match:
                left = match.end()
                break
            stop, span = start, span * 2
        else:
            left = 0

    limit -= left
    if limit >= 128 and new.endswith(view[-128:]):
        tail, high = 128, limit
        while high - tail > 64:
            mid = (tail + high) // 2
            if new.endswith(view[-mid:-tail], 0, len(new) - tail):
                tail = mid
            else:
                high = mid
        match = separator(old, len(old) - tail)
        tail = len(old) - match.start() if match else 0
    return old[left:len(old) - tail], new[left:len(new) - tail]


def _cancel(removed, added):
    """Group unmatched byte strings by signed change in multiplicity."""
    before, after = Counter(removed), Counter(added)
    if len(before) == len(removed) and len(after) == len(added):
        return {-1: b'\n'.join(before.keys() - after.keys()),
                1: b'\n'.join(after.keys() - before.keys())}

    groups = {}
    for part, n in before.items():
        weight = after.pop(part, 0) - n
        if weight:
            groups.setdefault(weight, []).append(part)
    for part, n in after.items():
        groups.setdefault(n, []).append(part)
    return {w: b'\n'.join(parts) for w, parts in groups.items()}


def _pieces(old, new, separator):
    """Return weighted replacement text, or None for a fresh count."""
    if old is None or len(new) < 512 or len(old) > 2 * len(new):
        return None
    a, b = _window(old, new, separator)
    pieces = []
    if len(a) + len(b) >= 4096:
        # Blank lines anchor variable-length groups despite earlier insertions.
        for gap in (b'\n\n', b'\r\n\r\n'):
            if gap in a and gap in b:
                groups = _cancel(a.split(gap), b.split(gap))
                a = groups.pop(-1, b'')
                b = groups.pop(1, b'')
                pieces.extend(groups.items())
                break
    if len(a) + len(b) >= 4096 and (b'\n' in a or b'\r' in a):
        pieces.extend(_cancel(a.splitlines(), b.splitlines()).items())
    else:
        pieces.extend(((-1, a), (1, b)))
    if sum(len(text) for _, text in pieces) >= len(new):
        return None
    return pieces


def make(vocabulary, k):
    ids = {word: i for i, word in enumerate(vocabulary)}
    words = re.compile(rb'\w+').findall
    separator = re.compile(rb'\W').search
    bits = len(vocabulary).bit_length()
    mask = (1 << bits) - 1
    capacity = k + max(k, 32)

    def tally(text):
        # All digit-led runs are absent from the valid vocabulary.
        bag = Counter(words(text))
        if len(bag) > len(ids):
            return {i: bag[w] for w, i in ids.items() if w in bag}
        return {ids[w]: n for w, n in bag.items() if w in ids}

    previous = answer = None
    counts = {}
    leaders = set()
    ceiling = 0

    def rank(document):
        nonlocal previous, answer, counts, leaders, ceiling
        if document == previous:
            return answer
        pieces = _pieces(previous, document, separator)
        if pieces is None:
            counts = tally(document)
            rebuild = True
        else:
            delta = {}
            for weight, text in pieces:
                if text:
                    for i, n in tally(text).items():
                        delta[i] = delta.get(i, 0) + weight * n
            touched = False
            for i, change in delta.items():
                if not change:
                    continue
                old = counts.get(i, 0)
                new = old + change
                if new:
                    counts[i] = new
                else:
                    del counts[i]
                was, now = i - (old << bits), i - (new << bits)
                if was < ceiling:
                    leaders.remove(was)
                    touched = True
                if now < ceiling:
                    leaders.add(now)
                    touched = True
            if not touched:
                previous = document
                return answer
            rebuild = ceiling < 0 and len(leaders) < k

        # All scores below the exclusive ceiling are represented. Keep
        # some spare leaders to absorb demotions without a global sort.
        if rebuild:
            ordered = sorted(i - (n << bits) for i, n in counts.items())
        else:
            ordered = sorted(leaders)
        if len(ordered) > capacity:
            ceiling = ordered[capacity]
            leaders = set(ordered[:capacity])
        elif rebuild:
            ceiling = 0
            leaders = set(ordered)

        result = [score & mask for score in ordered[:k]]
        if len(result) < k:
            for i in range(k):
                if i not in counts:
                    result.append(i)
                    if len(result) == k:
                        break
        answer = tuple(result)
        previous = document
        return answer

    return rank
