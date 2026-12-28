"""Share a bounded reverse search and solve distinct clipped translations."""

from itertools import islice
from operator import length_hint


def _probe(kind, cap, rows, widths, state, budget):
    """Resume two backward threshold proofs. Return cut, reset and pending work."""
    cursor, up, down, upper_end, lower_end = state
    stop = max(0, cursor - budget)
    indices = range(cursor - 1, stop - 1, -1)
    if kind == "queues":
        # The guaranteed increment is never positive.
        for i in indices:
            service, arrivals = rows[i]
            down += service - len(arrivals)
            if down >= cap:
                return lower_end, 0, None
            if down < 0:
                down, lower_end = 0, i
    elif kind == "exposure":
        for i in indices:
            bias, scale, _ = rows[i]
            up += bias
            down -= bias + scale
            if up >= cap:
                return upper_end, cap, None
            if down >= cap:
                return lower_end, 0, None
            if up < 0:
                up, upper_end = 0, i
            if down < 0:
                down, lower_end = 0, i
    else:
        narrow, wide = widths
        for i in indices:
            sign, line = rows[i]
            neg = -len(line)
            if not neg:
                continue
            # An empty opposite proof always restarts on a nonzero move.
            # Its maximum magnitude matters only if it had made progress.
            if sign > 0:
                up -= neg // wide
                if up >= cap:
                    return upper_end, cap, None
                if down:
                    down += neg // narrow
                    if down >= 0:
                        continue
                down, lower_end = 0, i
            else:
                down -= neg // wide
                if down >= cap:
                    return lower_end, 0, None
                if up:
                    up += neg // narrow
                    if up >= 0:
                        continue
                up, upper_end = 0, i
    pending = (stop, up, down, upper_end, lower_end) if stop else None
    return 0, None, pending


def _short_tail(kind, cap, requests, tail, fixed):
    """A short, proven tail can be cheaper to replay than to index."""
    out = []
    if kind == "exposure":
        base = fixed
        for bias, scale, _ in tail:
            if (bias + scale > 0 if fixed else bias < 0):
                break
            base += bias
        else:
            for key, _ in requests:
                x = base
                for _, scale, mask in tail:
                    x += (scale * mask[key] + 127) // 255
                out.append(0 if x < 0 else cap if x > cap else x)
            return tuple(out)
        for key, _ in requests:
            x = fixed
            for bias, scale, mask in tail:
                x += bias + (scale * mask[key] + 127) // 255
                x = 0 if x < 0 else cap if x > cap else x
            out.append(x)
    elif kind == "wrap":
        lengths = []
        for sign, line in tail:
            if sign != tail[0][0]:
                break
            lengths.append(len(line))
        else:
            for key, _ in requests:
                x = fixed
                width = -key
                for n in lengths:
                    x -= sign * (n // width)
                out.append(0 if x < 0 else cap if x > cap else x)
            return tuple(out)
        for key, _ in requests:
            x = fixed
            for sign, line in tail:
                x -= sign * (-len(line) // key)
                x = 0 if x < 0 else cap if x > cap else x
            out.append(x)
    else:
        known = {}
        for key, _ in requests:
            if key not in known:
                x = fixed
                for service, arrivals in tail:
                    x += arrivals.count(key) - service
                    x = 0 if x < 0 else cap if x > cap else x
                known[key] = x
            out.append(known[key])
    return tuple(out)


def _table(bias, scale):
    """Fill constant runs when many input bytes round to the same result."""
    if scale >= 64:
        return tuple(bias + (scale * j + 127) // 255 for j in range(256))
    cells = []
    for value in range(scale):
        stop = ((value + 1) * 255 - 128) // scale + 1
        cells.extend([bias + value] * (stop - len(cells)))
    cells.extend([bias + scale] * (256 - len(cells)))
    return tuple(cells)


def _palette(rows, cut, remaining):
    # Limit table storage to eight cells per row and estimate three uses per cell.
    count = len(rows) - cut
    budget = count * min(8, remaining // 3) // 256
    if not budget:
        return None
    tables = {}
    for bias, scale, _ in islice(reversed(rows), count):
        tables[bias, scale] = None
        if len(tables) > budget:
            return None
    for bias, scale in tables:
        tables[bias, scale] = _table(bias, scale)
    return [(tables[bias, scale], mask)
            for bias, scale, mask in islice(reversed(rows), count)]


# Each kernel maintains the same extrema of reverse sums. Keep the increment
# calculation inside the loop to avoid dispatching once per individual update.
def _exposure(key, cap, backwards):
    total = bottom = top = 0
    for bias, scale, mask in backwards:
        total += bias + (scale * mask[key] + 127) // 255
        if total > top:
            if total - bottom >= cap:
                return 0, cap + bottom, cap + bottom
            top = total
        elif total < bottom:
            if top - total >= cap:
                return 0, top, top
            bottom = total
    return total, top, cap + bottom


def _lookup(key, cap, backwards):
    total = bottom = top = 0
    for table, mask in backwards:
        total += table[mask[key]]
        if total > top:
            if total - bottom >= cap:
                return 0, cap + bottom, cap + bottom
            top = total
        elif total < bottom:
            if top - total >= cap:
                return 0, top, top
            bottom = total
    return total, top, cap + bottom


def _queues(key, cap, rows, cut, fixed, pending):
    i = len(rows)
    total = bottom = top = 0
    while i > cut:
        i -= 1
        service, arrivals = rows[i]
        if pending and len(arrivals) >= 64:
            # Pay in advance for expensive counts. A new proof may let us
            # skip this string and all earlier arrivals.
            cut, fixed, pending = _probe(
                "queues", cap, rows, None, pending, len(arrivals) // 64)
            if i < cut:
                # A zero at the current frontier still produces the proved
                # zero at cut by monotonicity, even if we passed cut already.
                break
        total += arrivals.count(key) - service
        if total > top:
            if total - bottom >= cap:
                total, top = 0, cap + bottom
                break
            top = total
        elif total < bottom:
            if top - total >= cap:
                total, bottom = 0, top - cap
                break
            bottom = total
    return (total, top, cap + bottom), cut, fixed, pending, len(rows) - i


def _wrap(key, cap, backwards):
    total = bottom = top = 0
    for sign, line in backwards:
        total -= sign * (-len(line) // key)
        if total > top:
            if total - bottom >= cap:
                return 0, cap + bottom, cap + bottom
            top = total
        elif total < bottom:
            if top - total >= cap:
                return 0, top, top
            bottom = total
    return total, top, cap + bottom


def improved(payload):
    kind, cap, requests, rows = payload
    q, n = len(requests), len(rows)
    if not q:
        return ()
    if not n:
        return tuple(x for _, x in requests)

    fold = _exposure if kind == "exposure" else _wrap
    if q == 1 and kind != "queues":
        key, x = requests[0]
        delta, low, high = fold(key, cap, reversed(rows))
        x += delta
        return (low if x < low else high if x > high else x,)

    widths = (min(requests)[0], max(requests)[0]) if kind == "wrap" else None
    state = (n, 0, 0, n, n)
    cut, fixed, pending = _probe(kind, cap, rows, widths, state, 4 * q)
    if cut == n:
        return (fixed,) * q
    if fixed is not None and n - cut <= 8:
        tail = rows[cut:]
        # A short queue tail can still contain arbitrarily costly byte scans.
        if kind != "queues" or sum(len(row[1]) for row in tail) <= 512:
            return _short_tail(kind, cap, requests, tail, fixed)

    profiles = {}
    out = []
    credit = 0
    palette = None
    prepared = False
    for key, x in requests:
        profile = profiles.get(key)
        if profile is None:
            # Pay for another shared probe with exact rows already visited.
            if credit and pending:
                cut, fixed, pending = _probe(kind, cap, rows, widths, pending, credit)
                credit = 0
                if cut == n:
                    return (fixed,) * q
            if kind == "exposure" and not pending and not prepared:
                palette = _palette(rows, cut, q - len(out))
                prepared = True
            if kind == "queues":
                profile, cut, fixed, pending, credit = _queues(
                    key, cap, rows, cut, fixed, pending)
                if cut == n:
                    return (fixed,) * q
            elif palette is not None:
                profile = _lookup(key, cap, palette)
            else:
                backwards = reversed(rows)
                if cut:
                    backwards = islice(backwards, n - cut)
                profile = fold(key, cap, backwards)
                if pending:
                    # A pending probe always means a complete, unsliced history.
                    credit = n - length_hint(backwards)
            if fixed is not None:
                # Collapse just this tail. Earlier profiles still map their
                # original starts, including later duplicates of those keys.
                delta, low, high = profile
                y = fixed + delta
                y = low if y < low else high if y > high else y
                profile = 0, y, y
            profiles[key] = profile
        delta, low, high = profile
        y = x + delta
        out.append(low if y < low else high if y > high else y)
    return tuple(out)
