"""Skip certified phases of constant-action runs and recover partial phases."""

from math import gcd


def _tank(state, runs):
    depth, speed = state
    energy = 0
    out = bytearray()
    up = bytes(range(8))
    down = up[::-1]
    # Sum of the squares through each legal speed.
    squares = (0, 1, 5, 14, 30, 55, 91, 140)
    for flow, left in runs:
        # Even a rising coast may hit the floor on the first signed
        # reading. One literal tick restores the nonnegative invariant.
        if left and depth < 0:
            if speed:
                speed -= 1
                out.append(speed)
            depth = max(0, depth + flow - speed)
            energy += speed * speed
            left -= 1
        radius = min(flow, 7 - flow)
        while left:
            delta = flow - speed
            if depth >= 20 and speed < 7:
                if 0 < delta <= radius and depth < 20 + delta:
                    direction = 1
                    hold = (depth - 9) // delta
                    break
                speed += 1
            elif depth <= 8 and speed:
                if 0 < -delta <= radius and depth > 8 + delta:
                    direction = -1
                    hold = (19 - depth) // -delta
                    break
                speed -= 1
            else:
                # Coast to the next possible control event.
                span = left
                if delta > 0 and speed < 7:
                    span = min(left, (19 - depth) // delta + 1)
                elif delta < 0 and speed:
                    span = min(left, (depth - 9) // -delta + 1)
                depth = max(0, depth + span * delta)
                energy += span * speed * speed
                left -= span
                continue
            out.append(speed)
            depth = max(0, depth + flow - speed)
            energy += speed * speed
            left -= 1
        else:
            continue

        # A threshold crossing with equal room on either side of the
        # inflow certifies a mirrored pair of ramps and coasts.
        r = abs(delta)
        lo, hi = flow - r, flow + r
        width = 2 * r
        half = width + hold
        rise = up[lo + 1:hi + 1]
        fall = down[8 - hi:8 - lo]
        first, second = (rise, fall) if direction > 0 else (fall, rise)
        copies, tail = divmod(left, half * 2)
        if copies:
            ramps = squares[hi] - squares[lo] + squares[hi - 1] - (squares[lo - 1] if lo else 0)
            energy += copies * (ramps + hold * (lo * lo + hi * hi))
            out.extend((first + second) * copies)
        for events in (first, second):
            if not tail:
                break
            steps = min(tail, half)
            changing = min(steps, width)
            coast = steps - changing
            out.extend(events[:changing])
            end = speed + direction * changing
            depth += steps * (flow - speed) - direction * (changing * (changing + 1) // 2 + coast * changing)
            if direction > 0:
                energy += squares[end] - squares[speed]
            else:
                energy += squares[speed - 1] - (squares[end - 1] if end else 0)
            energy += coast * end * end
            speed = end
            direction = -direction
            tail -= steps
    return (depth, speed), energy, bytes(out)


def _printing(state, runs):
    last, older = state
    out = bytearray()
    seen = [-1] * 225
    for gray, left in runs:
        if not left:
            continue
        bias = 4 * gray + 2
        # The closed error square admits an exact direct-addressed index.
        # Other starting errors can be evaluated literally until entry.
        while left and not (-7 <= last <= 7 and -7 <= older <= 7 and 0 <= gray <= 15):
            value = (3 * last + older + bias) // 4
            older = last
            if value >= 8:
                last = value - 15
                out.append(255)
            else:
                last = value
                out.append(0)
            left -= 1
        if not left:
            continue

        errors = [older, last]
        start = len(out)
        stop = start + left
        for i in range(start, stop):
            key = 15 * last + older
            j = seen[key]
            if j >= start:
                copies, rest = divmod(stop - i, i - j)
                pattern = out[j:]
                out.extend(pattern * copies)
                out.extend(pattern[:rest])
                end = j - start + rest
                last, older = errors[end + 1], errors[end]
                break
            seen[key] = i
            value = (3 * last + older + bias) // 4
            older = last
            if value >= 8:
                last = value - 15
                out.append(255)
            else:
                last = value
                out.append(0)
            errors.append(last)
    return (last, older), out.count(255), bytes(out)


def _bursts(u, v, du, dv, total, n, out):
    """For skewed weights, consume consecutive wins by solving both guards."""
    while n:
        if u >= 0 and v >= 0:
            span = min(n, 1 + u // (total - du), 1 + v // (total - dv))
            out.extend(b"\x00" * span)
            u += span * (du - total)
            v += span * (dv - total)
        elif v >= u:
            span = min(n, 1 + (-1 - u) // (total + du),
                       1 + (v - u) // (total + du - dv))
            out.extend(b"\x01" * span)
            u += span * (du + total)
            v += span * dv
        else:
            span = min(n, 1 + (-1 - v) // (total + dv),
                       1 + (u - v - 1) // (total + dv - du))
            out.extend(b"\x02" * span)
            u += span * du
            v += span * (dv + total)
        n -= span
    return u, v


def _rotations(u, v, du, dv, total, n, out):
    """Advance while undebited priorities keep their order within one debit."""
    retries = 0
    while n:
        span = n
        for gap, drift in ((u, du), (v, dv), (v - u, dv - du)):
            # For the lower ID first, the two safe bands are [-D,0) and [0,D).
            offset = gap + total if gap < 0 else gap
            if not 0 <= offset < total:
                span = 0
                break
            if drift > 0:
                span = min(span, 1 + (total - 1 - offset) // drift)
            elif drift < 0:
                span = min(span, 1 + offset // -drift)
        if not span:
            # A recent boundary can leave one worker a debit behind.
            if retries == 3:
                break
            retries += 1
            span = 1
        else:
            retries = 0
        order = bytes(sorted((0, 1, 2), key=(0, u, v).__getitem__))
        copies, rest = divmod(span, 3)
        out.extend(order * copies)
        u += span * du
        v += span * dv
        if rest:
            tail = order[:rest]
            out.extend(tail)
            p = tail.count(0)
            q = tail.count(1)
            u += (q - p) * total
            v += (rest - 2 * p - q) * total
        n -= span
    return u, v, n


def _switches(jobs, previous):
    """Count adjacent changes in native integer operations over byte lanes."""
    count = 0
    for start in range(0, len(jobs), 65536):
        block = jobs if len(jobs) <= 65536 else jobs[start:start + 65536]
        bits = int.from_bytes(block, "little")
        changes = bits ^ (bits >> 8)
        count += changes.bit_count() - (changes & (changes >> 1)).bit_count()
        # The last lane was compared with zero. Replace this phantom edge.
        count -= block[-1] != 0
        count += previous >= 0 and previous != block[0]
        previous = block[-1]
    return count


def _dispatch(state, runs):
    x, y, z, previous = state
    mass = x + y + z
    u, v = x - y, x - z
    jobs = bytearray()
    chunks = []
    written = extra = 0
    for (a, b, c), left in runs:
        if not left:
            continue
        total = a + b + c
        period = total // gcd(a, b, c)
        du, dv = a - b, a - c
        ax, ay = du - total, dv - total
        bx, cy = du + total, dv + total
        u += du
        v += dv
        # Each deposit is already included before the next comparison.
        skewed = rotating = False
        if min(left, period) >= 32:
            largest = max(a, b, c)
            skewed = 16 * largest >= 15 * total
            rotating = 64 * (largest - min(a, b, c)) <= total
        while left:
            length = period if left >= 2 * period else left
            start_u, start_v = u, v
            if skewed:
                u, v = _bursts(u, v, du, dv, total, length, jobs)
            else:
                pending = length
                if rotating:
                    u, v, pending = _rotations(u, v, du, dv, total, length, jobs)
                    if pending:
                        rotating = False
                for _ in range(pending):
                    if u >= 0 and v >= 0:
                        u += ax
                        v += ay
                        jobs.append(0)
                    elif v >= u:
                        u += bx
                        v += dv
                        jobs.append(1)
                    else:
                        u += du
                        v += cy
                        jobs.append(2)
            left -= length
            if left and u == start_u and v == start_v:
                copies, rest = divmod(left, length)
                cycle = jobs[-length:]
                # Leave one copy in the decision trace. Additional laps
                # start and finish with the same previous worker.
                extra += copies * _switches(cycle, cycle[-1])
                chunks.append(jobs[written:])
                chunks.append(cycle * copies)
                written = len(jobs)
                if rest:
                    # Decode the last partial block from the debits it emits.
                    tail = cycle[:rest]
                    jobs.extend(tail)
                    p = tail.count(0)
                    q = tail.count(1)
                    u += rest * du + (q - p) * total
                    v += rest * dv + (rest - 2 * p - q) * total
                break
        u -= du
        v -= dv
    x = (mass + u + v) // 3
    switches = extra + _switches(jobs, previous)
    if jobs:
        previous = jobs[-1]
    if chunks:
        chunks.append(jobs[written:])
        output = b"".join(chunks)
    else:
        output = bytes(jobs)
    return (x, x - u, x - v, previous), switches, output


def improved(payload):
    """Return the exact final state, integer tally and ordered output bytes."""
    kind, state, runs = payload
    if kind == "tank":
        return _tank(state, runs)
    if kind == "print":
        return _printing(state, runs)
    if kind == "dispatch":
        return _dispatch(state, runs)
    raise ValueError(kind)
