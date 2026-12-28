"""Factor a schedule into a start correction and shared ordered output."""

from bisect import bisect_left, bisect_right
from itertools import accumulate
from math import gcd


class _Path:
    """Index an unvisited path up to a loop or a join with an older path."""

    __slots__ = ("ends", "scores", "tape", "follow", "period", "gain", "loop")

    def finish(self, data, successor, distance, gain, cut):
        self.tape = bytes(data)
        if successor[-1] is self:
            self.follow = None
            self.period = distance
            self.gain = gain
            self.loop = self.tape[cut:]
        else:
            self.follow = successor

    def extend(self, end):
        # Append whole loops, at least doubling the available length.
        size = len(self.loop)
        self.tape += self.loop * ((max(end - len(self.tape), len(self.tape))
                                   + size - 1) // size)


def _layout(width, items, requests):
    # The same first unplaced item gives the same stream of full lines.
    prefix = tuple(accumulate(items, initial=0))
    span = prefix[-1]
    owner = {}

    def trace(i):
        path = _Path()
        data = bytearray()
        ends = path.ends = [0]
        scores = path.scores = [0]
        while i not in owner:
            owner[i] = len(data), path
            target = (prefix[i] + width) % span
            i = bisect_right(prefix, target) - 1
            gap = target - prefix[i]
            used = width - gap
            data.append(used)
            ends.append(ends[-1] + used)
            scores.append(scores[-1] + gap * gap)
        successor = owner[i]
        cut = successor[0]
        if successor[-1] is path:
            distance = ends[-1] - ends[cut]
            cost = scores[-1] - scores[cut]
        else:
            distance = cost = 0
        path.finish(data, successor, distance, cost, cut)

    result = []
    for used, n, total in requests:
        amount = used + n * span
        if amount <= width:
            result.append((amount, total, b""))
            continue
        target = (width - used) % span
        phase = bisect_right(prefix, target) - 1
        gap = target - prefix[phase]
        first = width - gap
        amount -= first
        total += gap * gap
        head = bytes((first,))
        if amount <= width:
            result.append((amount, total, head))
            continue
        if phase not in owner:
            trace(phase)
        i, path = owner[phase]
        parts = None
        # Remove just enough width to leave the last line open.
        while True:
            ends, scores = path.ends, path.scores
            target = ends[i] + amount - width
            total -= scores[i]
            extra = 0
            if target > ends[-1]:
                if path.follow is not None:
                    if parts is None:
                        parts = [head]
                    parts.append(path.tape[i:])
                    amount -= ends[-1] - ends[i]
                    total += scores[-1]
                    i, path = path.follow
                    continue
                laps = 1 + (target - ends[-1] - 1) // path.period
                target -= laps * path.period
                total += laps * path.gain
                extra = laps * len(path.loop)
            j = bisect_left(ends, target)
            amount = width + target - ends[j]
            total += scores[j]
            stop = j + extra
            if stop > len(path.tape):
                path.extend(stop)
            tail = path.tape[i:stop]
            if parts is None:
                label = head + tail
            else:
                parts.append(tail)
                label = b"".join(parts)
            result.append((amount, total, label))
            break
    return tuple(result)


def _pixels(scale, levels, start, rows):
    data = bytearray()
    for _ in range(rows):
        for level in levels:
            start += level
            carry = start >= scale
            if carry:
                start -= scale
            data.append(carry)
    return data


def _dither(scale, levels, requests):
    step = sum(levels)
    g = gcd(scale, step)
    period = scale // g
    inv = pow(step // g, -1, period)
    size = len(levels)
    longest = max(n for _, n, _ in requests)
    if g == 1 and longest >= period:
        # Every client lies on this one orbit. Every rotation is a slice.
        strip = bytes(_pixels(scale, levels, 0, period))
        tape = strip * ((longest + 2 * period - 2) // period)
        result = []
        for s, n, total in requests:
            gain, end = divmod(s + n * step, scale)
            pos = (s * inv % period) * size
            result.append((end, total + gain, tape[pos:pos + n * size]))
        return tuple(result)

    # Row k with offset z starts at (k * step mod scale) + z.
    sparse = longest < period
    # Index all offsets directly only when even one complete strip
    # per offset fits in the longest requested output.
    table = scale <= longest and g <= len(requests)
    if table:
        keys = range(g)
    else:
        groups = {}
        result = [None] * len(requests)
        intervals = []
        for index, (s, n, total) in enumerate(requests):
            if not n:
                result[index] = s, total, b""
                continue
            quotient, z = divmod(s, g)
            k = quotient * inv % period
            groups.setdefault(z, []).append((index, k))
            if sparse:
                intervals.append((k, min(k + n, period)))
                if k + n > period:
                    intervals.append((0, k + n - period))
        if not groups:
            return tuple(result)
        keys = sorted(groups)

    # Discard unrequested gaps, preserving the cyclic order of the rows.
    origin = keys[0]
    if sparse:
        runs = []
        for a, b in sorted(intervals):
            if runs and a <= runs[-1][1]:
                runs[-1][1] = max(runs[-1][1], b)
            else:
                runs.append([a, b])
        starts, dropped = [], []
        data = bytearray()
        for a, b in runs:
            starts.append(a)
            dropped.append(a - len(data) // size)
            data.extend(_pixels(scale, levels, (a * step) % scale + origin, b - a))
    else:
        data = _pixels(scale, levels, origin, period)

    # Each interior prefix can change its cumulative quotient at just
    # one row as z increases. Two adjacent pixel parities change there.
    changes = {}
    if len(keys) > 1:
        prefix = 0
        for j, level in enumerate(levels):
            prefix += level
            quotient, rem = divmod(prefix, g)
            threshold = g - rem
            if origin < threshold <= keys[-1]:
                row = (-1 - quotient) * inv % period
                if sparse:
                    r = bisect_right(starts, row) - 1
                    if r < 0 or row >= runs[r][1]:
                        continue
                    row -= dropped[r]
                key = threshold if table else keys[bisect_left(keys, threshold)]
                changes.setdefault(key, []).append(row * size + j)

    if table:
        strips = []
    else:
        view = memoryview(data)
    tape = None
    for z in keys:
        if z in changes:
            for j in changes[z]:
                data[j] ^= 1
                data[j + 1] ^= 1
            tape = None
        if table:
            if tape is None:
                strip = bytes(data)
                tape = [strip, strip]
            strips.append(tape)
            continue
        for index, k in groups[z]:
            s, n, total = requests[index]
            if sparse:
                k -= dropped[bisect_right(starts, k) - 1]
            a = k * size
            b = a + n * size
            if b <= len(data):
                label = bytes(view[a:b])
            elif n <= period:
                label = bytes(view[a:]) + bytes(view[:b - len(data)])
            else:
                if tape is None or len(tape) < b:
                    copies = (b + len(data) - 1) // len(data)
                    tape = bytes(data) * copies
                label = tape[a:b]
            gain, end = divmod(s + n * step, scale)
            result[index] = end, total + gain, label
    if table:
        result = []
        for s, n, total in requests:
            q, z = divmod(s, g)
            a = (q * inv % period) * size
            b = a + n * size
            record = strips[z]
            if b > len(record[1]):
                length = len(record[0])
                record[1] = record[0] * ((b + length - 1) // length)
            gain, end = divmod(s + n * step, scale)
            result.append((end, total + gain, record[1][a:b]))
    return tuple(result)


def _dispatch(workers, schedule, requests):
    # A duplicate mask covers the wrap, even when the cursor equals workers.
    bound = 1 << workers
    masks = tuple((mask & (bound - 1)) * (bound + 1) for mask in schedule)
    size = len(masks)
    first = masks[0]
    choices = first.bit_count() // 2
    # A later anchor adds a prefix to the output assembly. Rotate only
    # if the bound on the number of ticket visits falls by at least half.
    pivot = 0
    if choices > 2 and size > 2:
        best = choices * size // 2
        for i in range(1, (size + 1) // 2):
            work = i * choices + size * (masks[i].bit_count() // 2)
            if work <= best:
                pivot, best = i, work
    if sum(n for _, n, _ in requests) < masks[pivot].bit_count() // 2:
        # Avoid speculative graph exploration for short batches.
        result = []
        for s, n, total in requests:
            output = bytearray()
            for _ in range(n):
                for mask in masks:
                    bits = mask >> s
                    skip = (bits & -bits).bit_length() - 1
                    total += skip
                    s = (s + skip) % workers
                    output.append(s)
                    s += 1
            result.append((s % workers, total, bytes(output)))
        return tuple(result)

    rest = masks[pivot + 1:]
    owner = [None] * workers
    entries = [None] * workers
    if pivot:
        prefixes = [None] * workers
        before = masks[1:pivot + 1]

        def lead(worker):
            cached = prefixes[worker]
            if cached is None:
                chosen, cost = worker, 0
                head = bytearray()
                for mask in before:
                    head.append(chosen)
                    bits = mask >> (chosen + 1)
                    skip = (bits & -bits).bit_length() - 1
                    cost += skip
                    chosen = (chosen + 1 + skip) % workers
                cached = prefixes[worker] = bytes(head), cost, chosen
            return cached

    def trace(chosen):
        path = _Path()
        ends = path.ends = [0]
        scores = path.scores = [0]
        data = bytearray()
        cost = 0
        while owner[chosen] is None:
            # Bias excludes the cost of reaching this anchor worker.
            owner[chosen] = len(ends) - 1, cost, path
            data.append(chosen)
            for mask in rest:
                bits = mask >> (chosen + 1)
                skip = (bits & -bits).bit_length() - 1
                cost += skip
                chosen = (chosen + 1 + skip) % workers
                data.append(chosen)
            ends.append((chosen + 1) % workers)
            scores.append(cost)
            bits = first >> (chosen + 1)
            skip = (bits & -bits).bit_length() - 1
            cost += skip
            chosen = (chosen + 1 + skip) % workers
            if pivot:
                head, advance, chosen = lead(chosen)
                data.extend(head)
                cost += advance
        successor = owner[chosen]
        cut, base, _ = successor
        path.finish(data, successor, len(ends) - 1 - cut, cost - base, cut * size)
        if path.follow is not None:
            # Charge the skip into the older path only if a request enters it.
            path.gain = cost

    result = []
    for s, n, total in requests:
        if not n:
            result.append((s, total, b""))
            continue
        entry = entries[s]
        if entry is None:
            bits = first >> s
            skip = (bits & -bits).bit_length() - 1
            chosen = (s + skip) % workers
            head = b""
            if pivot:
                head, advance, chosen = lead(chosen)
                skip += advance
            if owner[chosen] is None:
                trace(chosen)
            i, bias, path = owner[chosen]
            entry = entries[s] = i, skip - bias, path, head
        i, correction, path, head = entry
        total += correction
        parts = [head] if head else None
        while True:
            stop = i + n
            j = stop
            if j >= len(path.ends):
                if path.follow is not None:
                    if parts is None:
                        parts = []
                    parts.append(path.tape[i * size:])
                    n = j - len(path.ends) + 1
                    total += path.gain
                    i, bias, path = path.follow
                    total -= bias
                    continue
                laps = 1 + (j - len(path.ends)) // path.period
                j -= laps * path.period
                total += laps * path.gain
            # Stop at the end of the original schedule, before the
            # byte prefix used to reach the next anchor.
            end = stop * size - pivot
            if end > len(path.tape):
                path.extend(end)
            label = path.tape[i * size:end]
            if parts is not None:
                parts.append(label)
                label = b"".join(parts)
            result.append((path.ends[j], total + path.scores[j], label))
            break
    return tuple(result)


def _events(records, tag):
    """Index successive positive records by the headroom to the boundary."""
    tape = bytearray()
    prev = 0
    for value in records:
        tape.append(tag)
        tape.append(value - prev)
        prev = value
    tape = bytes(tape)

    def suffix(room):
        i = bisect_right(records, room)
        return bytes((tag, records[i] - room)) + tape[2 * i + 2:]

    return suffix


def _converged(cap, changes, cut, low, high, downs, ups, upper, requests):
    # The first prefix whose range exceeds capacity forces every path
    # to the same wall. Only earlier records and this event vary.
    stock = cap if upper else 0
    cost = 0
    common = bytearray()
    for j in range(cut + 1, len(changes)):
        stock += changes[j]
        if stock < 0:
            common.extend((0, -stock))
            cost -= stock
            stock = 0
        elif stock > cap:
            common.extend((1, stock - cap))
            stock = cap
    common = bytes(common)
    excess = low + high - cap
    extra = bytes((int(upper), excess))
    lower_events = _events(downs, 0)
    upper_events = _events(ups, 1)

    def head(s):
        if upper:
            if s < low:
                return cost + low - s, lower_events(s) + extra + common
            return cost, upper_events(cap - s) + common
        if s > cap - high:
            return cost + excess, upper_events(cap - s) + extra + common
        return cost + low - s, lower_events(s) + common

    gain, repeat = head(stock)
    result = []
    for s, n, total in requests:
        if n:
            first, label = head(s)
            result.append((stock, total + first + (n - 1) * gain,
                           label + repeat * (n - 1)))
        else:
            result.append((s, total, b""))
    return tuple(result)


def _inventory(cap, changes, requests):
    low = high = drift = 0
    downs, ups = [], []
    for i, delta in enumerate(changes):
        drift += delta
        if drift > high:
            high = drift
            ups.append(high)
        elif -drift > low:
            low = -drift
            downs.append(low)
        else:
            continue
        if low + high > cap:
            return _converged(cap, changes, i, low, high, downs, ups,
                              drift == high, requests)

    # Reflect negative drift. First correct any deficit at the lower
    # wall. A later upper clip puts the process at its fixed point.
    flip = drift < 0
    if flip:
        drift = -drift
        low, high = high, low
        downs, ups = ups, downs
    ceiling = cap - high
    fixed = ceiling + drift
    lower_events = upper_events = repeat = None
    result = []
    for s, n, total in requests:
        if flip:
            s = cap - s
        end = s + drift * n
        if not n or (s >= low and end <= fixed):
            result.append((cap - end if flip else end, total, b""))
            continue
        label = b""
        if s < low:
            if lower_events is None:
                lower_events = _events(downs, int(flip))
            label = lower_events(s)
            if not flip:
                total += low - s
            end += low - s
            s = low
        if end > fixed:
            if upper_events is None:
                upper_events = _events(ups, int(not flip))
            if flip:
                total += end - fixed
            if s > ceiling:
                laps = n - 1
            else:
                laps, partial = divmod(end - fixed - 1, drift)
                s = ceiling + partial + 1
            label += upper_events(cap - s)
            if laps and drift:
                if repeat is None:
                    repeat = upper_events(cap - fixed)
                label += repeat * laps
            end = fixed
        result.append((cap - end if flip else end, total, label))
    return tuple(result)


def improved(payload):
    kind, limit, schedule, requests = payload
    requests = tuple(requests)
    if not schedule or not requests:
        return tuple((s, total, b"") for s, _, total in requests)
    if kind == "layout":
        return _layout(limit, schedule, requests)
    if kind == "dither":
        return _dither(limit, schedule, requests)
    if kind == "dispatch":
        return _dispatch(limit, schedule, requests)
    if kind == "inventory":
        return _inventory(limit, schedule, requests)
    raise ValueError("unknown schedule")
