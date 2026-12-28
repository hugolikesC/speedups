"""Final exports from independent interval updates."""

from bisect import bisect_left
from itertools import groupby
from struct import Struct


def _save(live, batch, jobs):
    """Freeze the common position vector once for a batch of dependent edits."""
    if len(batch) == 1:
        a, b, _, _, _ = batch[0]
        jobs.append((live[a:b], a, batch, False))
        return
    left = min(row[0] for row in batch)
    right = max(row[1] for row in batch)
    visits = sum(b - a for a, b, _, _, _ in batch)
    width = right - left
    if visits < width:
        # Avoid keeping a huge, almost empty envelope.
        for row in batch:
            a, b = row[:2]
            jobs.append((live[a:b], a, [row], False))
        return
    dense = visits >= max(96, 4 * width) and 3 * visits >= width * len(batch)
    jobs.append((live[left:right], left, batch, dense))


def _packed(kind, out, positions, offset, batch):
    """Attempt an exact packed replay. No output writes until all checks pass."""
    values = [out[i] for i in positions]
    count = len(values)
    if kind == 'paint':
        if positions[-1] >= 1 << 32:
            return False
        bits, code = (16, 'H') if positions[-1] < 65536 else (32, 'I')
        limit = 256
    else:
        bits, code, limit = 64, 'Q', 1 << 19
    if not all(type(x) is int and 0 <= x < limit for x in values):
        return False

    layout = Struct('<' + str(count) + code)
    data = int.from_bytes(layout.pack(*values), 'little')
    unit = ((1 << (bits * count)) - 1) // ((1 << bits) - 1)
    fields = unit * (limit - 1)
    if kind == 'paint':
        coords = int.from_bytes(layout.pack(*positions), 'little')
        half = unit << 7
        for a, b, weight, start, slope in reversed(batch):
            lo, hi = a - offset, b - offset
            if not (0 < weight <= 256 and
                    0 <= start + slope * positions[lo] < 65536 and
                    0 <= start + slope * positions[hi - 1] < 65536):
                return False
            span = (1 << (bits * hi)) - (1 << (bits * lo))
            ramp = start * (unit & span) + slope * (coords & span)
            shades = (ramp >> 8) & fields
            result = (weight * data + (256 - weight) * shades + half) >> 8
            data ^= (data ^ result) & fields & span
    else:
        high = max(values)
        half = unit << 28
        for a, b, _, rate, fee in reversed(batch):
            if type(rate) is not int or type(fee) is not int or rate < 0 or fee < 0:
                return False
            high = max(high, (high * rate + 500) // 1000 + fee)
            if high >= limit:
                return False
            # Round rate/1000 up on a grid fine enough that multiplying
            # by any allowed price adds strictly less than 1/1000.
            factor = ((rate << 29) + 999) // 1000
            result = (data * factor + half * (2 * fee + 1)) >> 29
            span = (1 << (64 * (b - offset))) - (1 << (64 * (a - offset)))
            data ^= (data ^ result) & fields & span

    final = layout.unpack(data.to_bytes(layout.size, 'little'))
    for i, value in zip(positions, final):
        out[i] = value
    return True


def _wrap(out, source, positions, left, right):
    if right:
        for i in positions:
            out[i] = left + source[i] + right
    else:
        for i in positions:
            out[i] = left + source[i]


def _replay(kind, out, jobs):
    for positions, offset, batch, dense in reversed(jobs):
        if kind == 'format':
            for (a, b), records in groupby(reversed(batch), key=lambda r: r[:2]):
                rows = list(records)
                left = ''.join(row[3] for row in reversed(rows))
                right = ''.join(row[4] for row in rows)
                _wrap(out, out, positions[a - offset:b - offset], left, right)
            continue
        if dense and _packed(kind, out, positions, offset, batch):
            continue
        for a, b, old, u, v in reversed(batch):
            targets = positions[a - offset:b - offset]
            if kind == 'paint':
                new = 256 - old
                for i in targets:
                    out[i] = (old * out[i] + new * ((u + v * i) >> 8) + 128) >> 8
            else:
                for i in targets:
                    out[i] = (out[i] * u + 500) // 1000 + v


def _prepare(kind, initial, steps):
    """Resolve bases immediately and retain only their dependent work."""
    out = list(initial)
    live = list(range(len(initial)))
    first = 0
    jobs = []
    batch = []
    last_lo = last_hi = None
    for lo, hi, old, u, v in reversed(steps):
        # Only a live reset changes the selection, and it ends the batch.
        if not batch or lo != last_lo or hi != last_hi:
            a = bisect_left(live, lo, first)
            b = bisect_left(live, hi, a)
            last_lo, last_hi = lo, hi
        if a == b:
            continue
        if old:
            batch.append((a, b, old, u, v))
            continue

        # A reset supplies the base value for exactly these positions.
        # Match on surviving positions even when the written ranges differ.
        after = None
        if batch:
            if kind != 'paint' and batch[-1][0] == a and batch[-1][1] == b:
                after = batch.pop()
            if batch:
                _save(live, batch, jobs)
                batch = []
        targets = live[a:b]
        if a == first:
            first = b  # Retire a prefix without shifting the whole suffix.
        elif 4 * (a - first) < len(live) - b:
            # Slide the shorter prefix right and retire its stale copy.
            next_first = first + (b - a)
            live[next_first:b] = live[first:a]
            first = next_first
        else:
            del live[a:b]
        if kind == 'paint':
            for i in targets:
                out[i] = (u + v * i) >> 8
        elif kind == 'format':
            if after:
                u = after[3] + u
                v += after[4]
            _wrap(out, initial, targets, u, v)
        else:
            if after:
                rate, extra = after[3], after[4]
                for i in targets:
                    base = (initial[i] * u + 500) // 1000 + v
                    out[i] = (base * rate + 500) // 1000 + extra
            else:
                for i in targets:
                    out[i] = (initial[i] * u + 500) // 1000 + v
        if first == len(live):
            break
    if batch:
        _save(live, batch, jobs)
    return out, jobs


def improved(payload):
    kind, initial, steps = payload
    if kind not in ('quotes', 'format', 'paint'):
        raise ValueError(kind)
    if not steps or not initial:
        return tuple(initial)
    out, jobs = _prepare(kind, initial, steps)
    _replay(kind, out, jobs)
    return tuple(out)
