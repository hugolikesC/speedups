"""Compile short step functions and evaluate longer ones beside the index."""

from bisect import bisect_right
from itertools import accumulate, repeat
from math import gcd, isqrt
from operator import itemgetter
from struct import Struct


def _add_rows(kind, rows, x, totals):
    if kind == "restock":
        for g, stock, limit, pack, cost in rows:
            if x > stock and limit > stock:
                need = (x if x < limit else limit) - stock
                totals[g] += ((need - 1) // pack + 1) * cost
    elif kind == "cards":
        for g, advance, inset, cap, pitch, frame in rows:
            width = x - inset
            lines = cap if width <= 0 else min(cap, 1 + (advance - 1) // width)
            totals[g] += frame + pitch * lines
    elif kind == "load":
        for g, start, end, watts in rows:
            if start <= x < end:
                totals[g] += watts
    elif kind == "kits":
        for g, units, price, first, bulk, second, volume in rows:
            q = units * x
            totals[g] += units * (price if q < first else bulk if q < second else volume)
    else:
        raise ValueError(kind)


def _compile(kind, rows, base, allowance):
    """Return a sorted prefix program and the rows excluded from it."""
    events, remaining = [], []
    add = events.append
    if kind == "load":
        for g, start, end, watts in rows:
            add((start, g, watts))
            add((end, g, -watts))
    elif kind == "kits":
        for g, units, price, first, bulk, second, volume in rows:
            base[g] += units * price
            add((1 + (first - 1) // units, g, units * (bulk - price)))
            add((1 + (second - 1) // units, g, units * (volume - bulk)))
    elif kind == "cards":
        short = min(allowance, 12)
        for row in rows:
            g, advance, inset, cap, pitch, frame = row
            a, r, origin = advance - 1, cap - 1, inset + 1
            if r > allowance:
                # Count distinct quotients before emitting even one event.
                if a >= (allowance + 1) ** 2:
                    remaining.append(row)
                    continue
                s = isqrt(a)
                if s + 1 + a // (s + 1) - a // r > allowance:
                    remaining.append(row)
                    continue
            base[g] += frame + cap * pitch
            if r <= short:
                for k in range(1, cap):
                    add((origin + a // k, g, -pitch))
            else:
                k = 1
                while k < cap:
                    q = a // k
                    stop = min(cap, 1 + a // q) if q else cap
                    add((origin + q, g, pitch * (k - stop)))
                    k = stop
    elif kind == "restock":
        for row in rows:
            g, stock, limit, pack, cost = row
            if limit <= stock or not cost:
                continue
            if limit - stock > allowance * pack:
                remaining.append(row)
                continue
            for x in range(stock + 1, limit + 1, pack):
                add((x, g, cost))
    else:
        raise ValueError(kind)
    events.sort(key=itemgetter(0))
    return events, remaining


def _lookup(low, high, table, points):
    left, right = table[0], table[-1]
    return tuple([left if x < low else right if x >= high else table[x - low + 1]
                  for x in points])


def _flat(base, events, points):
    """A short domain can use the actual coordinate as the rank."""
    low, high = events[0][0], events[-1][0]
    if _dense(high - low, len(events), len(points)):
        table = [tuple(base)]
        previous = low
        for x, g, delta in events:
            if x != previous:
                table.extend([tuple(base)] * (x - previous))
                previous = x
            base[g] += delta
        table.append(tuple(base))
        return _lookup(low, high, table, points)

    # Materialize a version after every event. Upper bounds skip tied interiors.
    cuts = list(map(itemgetter(0), events))
    versions = [tuple(base)]
    append = versions.append
    for _, g, delta in events:
        base[g] += delta
        append(tuple(base))

    ranks = map(bisect_right, repeat(cuts), points)
    return tuple(map(versions.__getitem__, ranks))


def _dense(span, events, requests):
    return span <= min(131072, requests // 2) and (requests >= 4 * events or 4 * span <= events)


def _stride(groups, events, requests):
    # Balance checkpoint slots and replay work, with at most eight slots per event.
    return min(groups, max((groups + 7) // 8, isqrt(events * groups // requests)))


def _sparse(kind, base, events, remaining, points):
    """Save periodic versions. Replay fewer than G edits on a cache miss."""
    stride = _stride(len(base), len(events), len(points))
    checkpoints = [tuple(base)]
    cuts = list(map(itemgetter(0), events))
    for end in range(stride, len(events) + 1, stride):
        for _, g, delta in events[end - stride:end]:
            base[g] += delta
        checkpoints.append(tuple(base))

    out, memo = [], {}
    for x in points:
        # The residual may distinguish two points with the same event rank.
        if remaining:
            key = x
        else:
            key = bisect_right(cuts, x)
        answer = memo.get(key)
        if answer is None:
            rank = bisect_right(cuts, x) if remaining else key
            block, offset = divmod(rank, stride)
            answer = checkpoints[block]
            if offset or remaining:
                values = list(answer)
                for _, g, delta in events[rank - offset:rank]:
                    values[g] += delta
                if remaining:
                    _add_rows(kind, remaining, x, values)
                answer = tuple(values)
            memo[key] = answer
        out.append(answer)
    return tuple(out)


def _packed(groups, rows, points):
    """Short carton domains permit a prefix array of packed group totals."""
    budget = min(32768, len(rows) * len(points) // 2)
    low = min(map(itemgetter(1), rows))
    width = max(map(itemgetter(2), rows)) - low
    if width <= 0:
        empty = (0,) * groups
        return tuple(empty for _ in points)
    stride = 1
    if width > budget:
        stride = 0
        for _, stock, _, pack, _ in rows:
            stride = gcd(stride, pack, stock - low)
            if stride * budget < width:
                return None
        width = 1 + (width - 1) // stride
        rows = [(g, (s - low) // stride, -((low - t) // stride), p // stride, c)
                for g, s, t, p, c in rows]
        origin = 0
    else:
        origin = low

    changes = [0] * width
    bound = 0
    for g, stock, limit, pack, cost in rows:
        if stock >= limit or cost == 0:
            continue
        steps = (limit - stock - 1) // pack + 1
        budget -= steps
        bound += steps * cost
        if cost < 0 or budget < 0 or bound >= 1 << 32:
            return None
        delta = cost << (g * 32)
        for i in range(stock - origin, limit - origin, pack):
            changes[i] += delta

    prefix = list(accumulate(changes, initial=0))
    layout = Struct(f"<{groups}I")
    unpack, size = layout.unpack, layout.size
    if stride != 1:
        points_scaled = (-((low - x) // stride) for x in points)
    else:
        points_scaled = points
    if len(points) >= 4 * width:
        table = [unpack(v.to_bytes(size, "little")) for v in prefix]
        return _lookup(origin + 1, origin + width, table, points_scaled)

    high = origin + width
    return tuple([unpack(prefix[0 if x <= origin else width if x >= high else x - origin]
                         .to_bytes(size, "little")) for x in points_scaled])


def improved(payload):
    kind, groups, rows, points = payload
    count = len(points)
    if not count:
        return ()
    base = [0] * groups
    if not rows:
        empty = tuple(base)
        return tuple(empty for _ in points)
    if count < 6:
        return _sparse(kind, base, (), rows, points)
    if kind == "restock" and groups <= 32:
        packed = _packed(groups, rows, points)
        if packed is not None:
            return packed

    allowance = min(max(2, count // 3), max(16, 131072 // len(rows)))
    events, remaining = _compile(kind, rows, base, allowance)
    if not events and not remaining:
        constant = tuple(base)
        return tuple(constant for _ in points)
    if not remaining and (len(events) + 1) * groups <= 65536 and len(events) <= 4 * count:
        return _flat(base, events, points)
    return _sparse(kind, base, events, remaining, points)
