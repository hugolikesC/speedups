"""Short-circuit three opaque predicates using within-batch timing evidence."""

from time import perf_counter_ns


def _sample(a, b, c, source, limit, out):
    """Consume fresh positions, emit their matches and price all six orders."""
    ab = ac = ba = bc = ca = cb = 0
    after_ab = after_ac = after_bc = 0
    total_a = total_b = total_c = 0
    count = 0
    for row in source:
        t0 = perf_counter_ns()
        x = a(row)
        t1 = perf_counter_ns()
        y = b(row)
        t2 = perf_counter_ns()
        z = c(row)
        t3 = perf_counter_ns()
        ta, tb, tc = t1 - t0, t2 - t1, t3 - t2
        total_a += ta
        total_b += tb
        total_c += tc

        # ab is the measured time for b on exactly the rows passing a.
        # after_ab is the time for c on the rows passing both a and b.
        if x:
            ab += tb
            ac += tc
            if y:
                after_ab += tc
                if z:
                    out.append(row)
        if y:
            ba += ta
            bc += tc
            if z:
                after_bc += ta
        if z:
            ca += ta
            cb += tb
            if x:
                after_ac += tb
        count += 1
        if count == limit:
            break
        if count == 2:
            # Limit early exposure to a dominant cost.
            total = total_a + total_b + total_c
            if total > 1400 and 5 * max(total_a, total_b, total_c) > 4 * total:
                break

    # Discount deeper calls slightly to favor inexpensive first tests in
    # close races. This adjustment shrinks with the number of observations.
    w = 2 * count
    a0, b0, c0 = (w + 2) * total_a, (w + 2) * total_b, (w + 2) * total_c
    abc = a0 + (w + 1) * ab + w * after_ab
    acb = a0 + (w + 1) * ac + w * after_ac
    bac = b0 + (w + 1) * ba + w * after_ab
    bca = b0 + (w + 1) * bc + w * after_bc
    cab = c0 + (w + 1) * ca + w * after_ac
    cba = c0 + (w + 1) * cb + w * after_bc

    # Break ties for the same first test by the cost of the second.
    best = min(abc, acb, bac, bca, cab, cba)
    if best == abc or best == acb:
        if acb < abc or (acb == abc and total_c < total_b):
            b, c = c, b
    elif best == bac or best == bca:
        if bca < bac or (bca == bac and total_c < total_a):
            a, b, c = b, c, a
        else:
            a, b = b, a
    elif cba < cab or (cba == cab and total_b < total_a):
        a, c = c, a
    else:
        a, b, c = c, a, b
    predicted = best // ((w + 1) * count)
    full = (total_a + total_b + total_c) // count
    return a, b, c, predicted, full, count


def run(predicates, rows):
    """Return matching original objects in order. All state is batch-local."""
    a, b, c = predicates
    n = len(rows)
    if n < 16:
        return [x for x in rows if a(x) and b(x) and c(x)]

    out = []
    it = iter(rows)
    limit = min(12, 2 + n // 300)
    a, b, c, expected, full, pos = _sample(a, b, c, it, limit, out)
    if n < 176 or (n < 1024 and full < 260) or (n < 416 and expected < 90):
        tail = [x for x in it if a(x) and b(x) and c(x)]
        if out:
            tail[:0] = out
        return tail

    # Measure equal-length runs. Cheap work gets fewer timing boundaries.
    span = max(40, min(1536, n // 18))
    if expected < 115 or full < 255:
        span = max(88, min(2048, n // 9))
    baseline = 0
    checkpoint = n // 6
    limit = max(6, limit)
    while pos + span + span // 2 < n:
        start = perf_counter_ns()
        out.extend([x for x in rows[pos:pos + span] if a(x) and b(x) and c(x)])
        elapsed = perf_counter_ns() - start
        pos += span
        if baseline:
            changed = ((elapsed > 1.35 * baseline and elapsed > 70 * span)
                       or (baseline > 1.6 * elapsed and baseline > 150 * span))
        else:
            changed = elapsed > 1.3 * expected * span

        # An unseen alternative may get faster while the active order stays
        # steady. Allow one extra check when its estimated cost is modest.
        if pos >= checkpoint:
            checkpoint = n
            if elapsed * n > 16 * span * limit * (full + 300):
                changed = True
        if changed:
            a, b, c, expected, full, used = _sample(
                a, b, c, rows[pos:pos + limit], limit, out
            )
            pos += used
            baseline = 0
        else:
            baseline = (baseline + elapsed) // 2 if baseline else elapsed

    out.extend([x for x in rows[pos:] if a(x) and b(x) and c(x)])
    return out
