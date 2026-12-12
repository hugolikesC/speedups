"""Select short-circuit orders using only work done on the current batch."""
from time import perf_counter_ns as _clock


def _trial(a, b, c, block, hits):
    start = _clock()
    survivors = [row for row in block if a(row)]
    split = _clock()
    matches = [row for row in survivors if b(row) and c(row)]
    end = _clock()
    hits.extend(matches)
    return split - start, len(block) - len(survivors), end - start


def _probe(a, b, c, rows, start, width):
    """Run three cyclic orders on disjoint blocks. Estimate their reversals."""
    hits = []
    i, j = start + width, start + 2 * width
    x, fa, abc = _trial(a, b, c, rows[start:i], hits)
    y, fb, bca = _trial(b, c, a, rows[i:j], hits)
    z, fc, cab = _trial(c, a, b, rows[j:j+width], hits)

    # Swapping the first two tests leaves the input to the third unchanged.
    # x, y, z are total first-stage times. fa, fb, fc count rejections.
    # Add one row's estimated cost for the leading pair to hedge against
    # a sample in which the second test happened to be skipped throughout.
    abc = width * abc + x + y
    bca = width * bca + y + z
    cab = width * cab + z + x
    scores = (abc, bca, cab,
              abc + y * fa - x * fb,
              bca + z * fb - y * fc,
              cab + x * fc - z * fa)
    return scores, hits, min(x, y, z), max(1, x, y, z)


def _choose(orders, local, remote, local_scale, remote_scale):
    # Compare 3 parts local time per row to 1 part from the other half.
    # Cross multiplication keeps the scores integral, even for unequal blocks.
    scores = [3 * remote_scale * u + local_scale * v
              for u, v in zip(local, remote)]
    index = scores.index(min(scores))
    return orders[index], local[index]


def _finish(rows, lo, end, i, width, hits, choice, out):
    """Check realized cost away from the central sample on longer halves."""
    (a, b, c), predicted = choice
    if end - lo >= 256:
        block = rows[lo:lo+8]
        start = _clock()
        matches = [x for x in block if a(x) and b(x) and c(x)]
        elapsed = _clock() - start
        out.extend(matches)
        lo += 8
        # A severe underestimate warrants one local retry on six fresh rows.
        if elapsed > 1600 and elapsed * width * (width + 1) > 32 * predicted:
            scores, extra, _, _ = _probe(a, b, c, rows, lo, 2)
            orders = ((a, b, c), (b, c, a), (c, a, b),
                      (b, a, c), (c, b, a), (a, c, b))
            a, b, c = orders[scores.index(min(scores))]
            out.extend(extra)
            lo += 6
    out.extend([x for x in rows[lo:i] if a(x) and b(x) and c(x)])
    out.extend(hits)
    out.extend([x for x in rows[i+3*width:end] if a(x) and b(x) and c(x)])


def run(predicates, rows):
    """Return each matching original row in order, including repeated references.

    The three predicates must be pure, total Boolean functions. Each position
    belongs to one block and each predicate slot is used at most once there.
    """
    a, b, c = predicates
    n = len(rows)
    if n < 96:
        return [row for row in rows if a(row) and b(row) and c(row)]

    orders = (predicates, (b, c, a), (c, a, b), (b, a, c), (c, b, a), (a, c, b))
    mid = n // 2
    m = min(6, max(2, n // 512))
    i = (mid - 3 * m) // 2
    left, first_hits, low, high = _probe(a, b, c, rows, i, m)

    # Spend fewer positions exploring when predicate prices differ sharply.
    # Reversing the cycle directly measures the three remaining orders.
    k = min(16, max(2, n * low // (64 * high)))
    j = mid + (n - mid - 3 * k) // 2
    scores, last_hits, _, _ = _probe(b, a, c, rows, j, k)
    bac, acb, cba, abc, cab, bca = scores
    right = (abc, bca, cab, bac, cba, acb)
    s, t = m * (m + 1), k * (k + 1)

    out = []
    _finish(rows, 0, mid, i, m, first_hits, _choose(orders, left, right, s, t), out)
    _finish(rows, mid, n, j, k, last_hits, _choose(orders, right, left, t, s), out)
    return out
