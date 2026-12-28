"""Accelerate constant-action runs with small, model-specific checkpoints."""

from math import gcd


def _tank(state, runs):
    depth, speed = state
    energy = 0
    events = bytearray()
    for inflow, left in runs:
        peaks = {}
        while left:
            if depth >= 20 and speed < 7:
                # Check recurrence only at this phase of an oscillation.
                # Inflow is fixed, so depth alone identifies the state here.
                if speed == inflow:
                    old = peaks.get(depth)
                    if old is None:
                        peaks[depth] = left, energy, len(events)
                    else:
                        previous, base, offset = old
                        copies, left = divmod(left, previous - left)
                        energy += copies * (energy - base)
                        events.extend(events[offset:] * copies)
                        if not left:
                            break
                speed += 1
            elif depth <= 8 and speed:
                speed -= 1
            else:
                # No speed event until a threshold permits a change.
                change = inflow - speed
                span = left
                if change > 0 and speed < 7:
                    span = min(left, 1 + (19 - depth) // change)
                elif change < 0 and speed:
                    span = min(left, 1 + (depth - 9) // -change)
                depth = max(0, depth + span * change)
                energy += span * speed * speed
                left -= span
                continue
            events.append(speed)
            depth += inflow - speed
            if depth < 0:
                depth = 0
            energy += speed * speed
            left -= 1
    return (depth, speed), energy, bytes(events)


def _halftone(state, runs):
    last, older = state
    dots = bytearray()
    for gray, left in runs:
        bias = 4 * gray + 2
        window = 1
        while left:
            a, b = last, older
            offset = len(dots)
            bound = min(left, window)
            for length in range(1, bound + 1):
                value = (3 * last + older + bias) // 4
                older = last
                if value >= 8:
                    last = value - 15
                    dots.append(255)
                else:
                    last = value
                    dots.append(0)
                if last == a and older == b:
                    copies, left = divmod(left - length, length)
                    if copies:
                        dots.extend(dots[offset:] * copies)
                    break
            else:
                left -= bound
                window *= 2
    return (last, older), dots.count(255), bytes(dots)


def _dispatch(state, runs):
    x, y, z, last = state
    mass = x + y + z
    u, v = x - y, x - z
    switches = 0
    jobs = bytearray()
    for (a, b, c), left in runs:
        if not left:
            continue
        total = a + b + c
        period = total // gcd(a, b, c)
        du, dv = a - b, a - c
        u0, v0 = du - total, dv - total
        u1, v2 = du + total, dv + total
        # Compare projected credits, folding the next increment into each debit.
        u += du
        v += dv
        while left:
            length = period if left >= 2 * period else left
            start_u, start_v = u, v
            prev, base, offset = last, switches, len(jobs)
            if last < 0:
                switches -= 1
            for _ in range(length):
                if u >= 0 and v >= 0:
                    u += u0
                    v += v0
                    winner = 0
                elif v >= u:
                    u += u1
                    v += dv
                    winner = 1
                else:
                    u += du
                    v += v2
                    winner = 2
                if winner != last:
                    switches += 1
                    last = winner
                jobs.append(winner)
            left -= length
            if left and u == start_u and v == start_v:
                # The last winner influences only the entry switch. Substitute
                # the cycle boundary for the original entry on every copy.
                first = jobs[offset]
                entry = prev >= 0 and prev != first
                per_copy = switches - base - entry + (last != first)
                copies, left = divmod(left, length)
                switches += copies * per_copy
                jobs.extend(jobs[offset:] * copies)
        u -= du
        v -= dv
    x = (mass + u + v) // 3
    return (x, x - u, x - v, last), switches, bytes(jobs)


def competitor(payload):
    kind, state, runs = payload
    if kind == "tank":
        return _tank(state, runs)
    if kind == "print":
        return _halftone(state, runs)
    if kind == "dispatch":
        return _dispatch(state, runs)
    raise ValueError(kind)
