"""Online integer reports. All indexes and replies belong to one call."""

from bisect import bisect_right
from itertools import accumulate, repeat
from math import gcd
from operator import itemgetter
from struct import Struct


def _scan(kind, groups, rows, points):
    """Exact fallback, including for unbounded integers and large ranges."""
    cache = {}
    replies = []
    for x in points:
        answer = cache.get(x)
        if answer is None:
            out = [0] * groups
            if kind == "load":
                for g, start, end, watts in rows:
                    if start <= x < end:
                        out[g] += watts
            elif kind == "cards":
                for g, advance, inset, cap, pitch, frame in rows:
                    space = x - inset
                    lines = cap if space <= 0 else min(cap, 1 + (advance - 1) // space)
                    out[g] += frame + pitch * lines
            elif kind == "kits":
                for g, units, price, first, bulk, second, volume in rows:
                    qty = x * units
                    rate = price if qty < first else bulk if qty < second else volume
                    out[g] += units * rate
            elif kind == "restock":
                for g, stock, limit, pack, cost in rows:
                    if x > stock and limit > stock:
                        short = (limit if x >= limit else x) - stock
                        out[g] += cost * (1 + (short - 1) // pack)
            else:
                raise ValueError(kind)
            answer = cache[x] = tuple(out)
        replies.append(answer)
    return tuple(replies)


def _cartons(groups, rows, points, budget):
    """One packed difference array over a short integer coordinate range."""
    if groups > 32:
        return None
    origin = min(map(itemgetter(1), rows))
    width = max(map(itemgetter(2), rows)) - origin
    if width <= 0:
        return None
    stride = 1
    if width > budget:
        # Only the first unit in each carton changes the bill. Coarser stock
        # units can shrink the range. Round requests and limits upward exactly.
        stride = 0
        for _, stock, _, pack, _ in rows:
            stride = gcd(stride, stock - origin, pack)
            if stride * budget < width:
                return None
        shift = origin
        rows = [(g, (s - shift) // stride, -((shift - t) // stride), p // stride, c)
                for g, s, t, p, c in rows]
        width = (width + stride - 1) // stride
        origin = 0

    changes = [0] * width
    ceilings = [0] * groups
    for g, stock, limit, pack, cost in rows:
        if limit <= stock or cost == 0:
            continue
        steps = 1 + (limit - stock - 1) // pack
        budget -= steps
        if budget < 0 or cost < 0:
            return None
        ceilings[g] += steps * cost
        if ceilings[g] >= 1 << 32:
            return None
        unit = cost << (32 * g)
        # Offset i first affects the answer at origin + i + 1.
        for i in range(stock - origin, limit - origin, pack):
            changes[i] += unit

    # Nonnegative contributions bounded in each lane cannot carry across it.
    table = list(accumulate(changes, initial=0))
    layout = Struct(f"<{groups}I")
    decode, size = layout.unpack, layout.size
    if stride > 1:
        points = (-((shift - x) // stride) for x in points)
    replies = []
    for x in points:
        offset = x - origin
        word = table[0 if offset < 0 else width if offset > width else offset]
        replies.append(decode(word.to_bytes(size, "little")))
    return tuple(replies)


def _reports(kind, groups, rows, points, budget):
    """Bucket simultaneous edits before ordering just the integer keys."""
    edits = {}
    prior = edits.get
    values = [0] * groups
    if kind == "load":
        if 2 * len(rows) > budget:
            return None
        for g, start, end, watts in rows:
            edits[start] = g, watts, prior(start)
            edits[end] = g, -watts, prior(end)
    elif kind == "kits":
        if 2 * len(rows) > budget:
            return None
        for g, units, price, first, bulk, second, volume in rows:
            values[g] += units * price
            a = (first - 1) // units + 1
            b = (second - 1) // units + 1
            edits[a] = g, units * (bulk - price), prior(a)
            edits[b] = g, units * (volume - bulk), prior(b)
    elif kind == "cards":
        for g, advance, inset, cap, pitch, frame in rows:
            values[g] += frame + pitch * cap
            a, origin = advance - 1, inset + 1
            if cap <= 16:
                budget -= cap - 1
                if budget < 0:
                    return None
                for k in range(1, cap):
                    x = origin + a // k
                    edits[x] = g, -pitch, prior(x)
            else:
                # All k with the same floor(a/k) remove a line at the same x.
                k = 1
                while k < cap:
                    budget -= 1
                    if budget < 0:
                        return None
                    q = a // k
                    end = min(cap, 1 + a // q) if q else cap
                    x = origin + q
                    edits[x] = g, (k - end) * pitch, prior(x)
                    k = end
    else:
        raise ValueError(kind)

    if (len(edits) + 1) * groups > 65536:
        return None
    cuts = sorted(edits)
    snapshots = [tuple(values)]
    for cut in cuts:
        node = edits[cut]
        while node is not None:
            g, delta, node = node
            values[g] += delta
        snapshots.append(tuple(values))

    ranks = map(bisect_right, repeat(cuts), points)
    return tuple(map(snapshots.__getitem__, ranks))


def competitor(payload):
    """Return a tuple of group tuples, consuming the positions in order once."""
    kind, groups, rows, points = payload
    count = len(points)
    if count >= 4 and rows:
        budget = min(8192, len(rows) * count // 2)
        if kind == "restock":
            answers = _cartons(groups, rows, points, budget)
        else:
            answers = _reports(kind, groups, rows, points, budget)
        if answers is not None:
            return answers
    return _scan(kind, groups, rows, points)
