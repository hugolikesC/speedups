"""Exact first matches across a shared boundary, without joining documents.

The caller has already ruled out a match wholly inside the head. For needle
length m, a crossing uses q units of the head and m-q units of one tail.
Precompute all valid q in descending groups. The head-side anchor searches
are shared across tails. Each group then needs at most one bounded substring
search per unresolved tail, using str.find or bytes.find.

All lengths count Python characters for str or bytes for bytes. Binary slices
use memoryview. Text anchors take O(m) temporary space, reused between groups.
There are at most logarithmically many groups, usually zero or one.
"""

from math import gcd


def _occurrences(text, pattern, left, right):
    """Find the progression of starts in [left, right], or None.

    The span right-left is at most len(pattern). With at least two hits,
    consecutive gaps are periods of the pattern. Any two successive gaps
    sum to at most its length. Their gcd is therefore a period. To see this
    directly, if a <= b are periods and a+b <= length, b-a is a period when
    positive. To compare entries i and i+b-a, go via i+b if it fits, and
    otherwise via i-a. Euclid's algorithm gives the gcd. Iterating over gaps
    works since the sum of all gaps is still at most the pattern length.

    The first and last copies cover their entire union. They agree in phase
    modulo that gcd, so every intervening multiple gives a hit. Thus the
    first two hits determine the step and there are no holes.
    """
    width = len(pattern)
    stop = right + width
    first = text.find(pattern, left, stop)
    if first < 0:
        return None
    second = text.find(pattern, first + 1, stop)
    if second < 0:
        return first, first, 1

    step = second - first
    good = second
    last = first + ((right - first) // step) * step
    if last == good:
        return first, last, step

    # A known occurrence already verifies the overlapping part of a proposed
    # copy a multiple of step farther along. Check only the uncovered end.
    # This also avoids a long reverse scan on repetitive near-misses.
    if text.startswith(pattern[-(last - good):], good + width):
        return first, last, step
    bad = last
    while bad - good > step:
        mid = good + ((bad - good) // (2 * step)) * step
        if text.startswith(pattern[-(mid - good):], good + width):
            good = mid
        else:
            bad = mid
    return first, good, step


def _intersection(a, b):
    """Intersect two finite arithmetic progressions by congruence lifting."""
    x, end_x, step_x = a
    y, end_y, step_y = b
    low, high = max(x, y), min(end_x, end_y)
    common = gcd(step_x, step_y)
    if low > high or (y - x) % common:
        return None
    modulus = step_y // common
    stride = step_x * modulus
    k = ((y - x) // common) * pow(step_x // common, -1, modulus)
    first = low + (x + k * step_x - low) % stride
    if first > high:
        return None
    return first, first + ((high - first) // stride) * stride, stride


def _blocks(head, needle, longest):
    """Yield (low, high, step) ranges of feasible head lengths, largest first."""
    n = len(head)
    lower = max(1, len(needle) - longest)
    upper = min(n, len(needle) - 1)
    if upper < lower:
        return
    # Two single-unit filters, each restricted to the possible start range.
    upper = needle.rfind(head[-1:], lower - 1, upper) + 1
    if upper < lower:
        return
    first = head.find(needle[:1], n - upper, n - lower + 1)
    if first < 0:
        return
    upper = n - first
    H = memoryview(head) if type(head) is bytes else head
    N = memoryview(needle) if type(needle) is bytes else needle

    while upper >= lower:
        # First search the initial L units with L <= q <= U <= 2L.
        # Tighten U to the largest surviving candidate hi. The first L
        # and last hi-L units then cover the entire overlap for every q.
        # Both anchor start ranges have span at most the anchor length.
        low = max(lower, (upper + 1) // 2)
        starts = _occurrences(head, N[:low], n - upper, n - low)
        if starts is not None:
            first, last, step = starts
            hi = n - first
            if first == last:
                if needle.startswith(H[first + low:], low):
                    yield hi, hi, 1
            else:
                lo = n - last
                rest = hi - low
                ends = _occurrences(needle, H[n - rest:], lo - rest, hi - rest)
                if ends is not None:
                    a, b, d = ends
                    group = _intersection((lo, hi, step), (a + rest, b + rest, d))
                    if group is not None:
                        yield group
        upper = low - 1


def _groups(head, needle, longest):
    """Join neighboring pieces of the same progression across group cuts."""
    groups = []
    for low, high, step in _blocks(head, needle, longest):
        if groups:
            prev_low, prev_high, prev_step = groups[-1]
            gap = prev_low - high
            if (prev_low == prev_high or prev_step == gap) and (low == high or step == gap):
                groups[-1] = low, prev_high, gap
                continue
        groups.append((low, high, step))
    return groups


def search(head, tails, needle) -> list[int]:
    """Find first offsets for typed rows after head.find(needle) returned -1.

    A group of at least two valid overlaps has lengths Q, Q-d, ... . Since
    both Q and Q-d match, the first Q units of the needle have period d.
    Write D for their last d units and S for the rest of the needle. The
    candidate tail prefixes are S, DS, DDS, ... in order of earliest offset.

    D is primitive. If it were a proper power of a shorter block of length
    e dividing d, the whole length-Q prefix, formed by repeating D backwards,
    would have period e. This would give a valid overlap Q-e strictly between
    Q and Q-d. The progression lists all valid overlaps in that interval.

    If the tail begins with D repeated j times followed by S, j >= 1, then
    DS occurs at (j-1)d. Any earlier occurrence starts with a full copy of D
    inside those j repeats, so must start at a multiple of d. Indeed a
    matching nontrivial rotation would give a shorter repeating block by
    taking the gcd of the rotation and d. The first DS is therefore enough.
    Check its alignment and all preceding repeats to reject false positives.
    """
    if not isinstance(tails, (list, tuple)):
        tails = tuple(tails)
    n, m = len(head), len(needle)
    longest = max(map(len, tails), default=0)
    groups = _groups(head, needle, longest)
    view = memoryview(needle) if type(needle) is bytes else needle
    result = [-1] * len(tails)
    for low, high, step in groups:
        # Keep only the current group's two suffixes live.
        suffix = view[high:]
        one_more = view[high - step:] if high != low else None
        minimum = m - high
        limit = m - low
        for i, tail in enumerate(tails):
            if result[i] >= 0 or len(tail) < minimum:
                continue
            if tail.startswith(suffix):
                result[i] = n - high
            elif one_more is not None:
                pos = tail.find(one_more, 0, limit)
                if pos >= 0 and pos % step == 0:
                    if pos == 0 or tail.startswith(view[high - pos:high]):
                        result[i] = n - high + step + pos

    # A crossing always precedes a match lying wholly in the tail.
    if longest >= m:
        for i, tail in enumerate(tails):
            if result[i] < 0 and len(tail) >= m:
                pos = tail.find(needle)
                if pos >= 0:
                    result[i] = n + pos
    return result
