"""Exact total balance for the fixed theatre rehearsal comprehension."""

from bisect import bisect_left


def _sessions(rows):
    by_length = {}
    for _, rent, length, equipment in rows:
        n, cost = by_length.get(length, (0, 0))
        by_length[length] = n + 1, cost + rent * length + equipment

    lengths = sorted(by_length)
    suffix = [(0, 0)]
    n = cost = 0
    for length in reversed(lengths):
        count, charge = by_length[length]
        n += count
        cost += charge
        suffix.append((n, cost))
    suffix.reverse()
    return lengths, suffix


def _coaches(rows):
    by_limit = {}
    for call, limit, prep, rate in rows:
        n, fixed, variable = by_limit.get(limit, (0, 0, 0))
        by_limit[limit] = n + 1, fixed + call + prep * rate, variable + rate

    limits = sorted(by_limit)
    suffix = [(0, 0, 0)]
    n = fixed = variable = 0
    for limit in reversed(limits):
        count, charge, per_minute = by_limit[limit]
        n += count
        fixed += charge
        variable += per_minute
        suffix.append((n, fixed, variable))
    suffix.reverse()
    return limits, suffix


def _one(scene, sessions, coaches):
    # A single scene needs only two independent filtered scans.
    cast, minutes, stipend, budget = scene
    rooms = rental = 0
    for _, rate, length, equipment in sessions:
        if minutes <= length:
            rooms += 1
            rental += rate * length + equipment
    if not rooms:
        return 0
    staff = fees = 0
    for call, limit, prep, rate in coaches:
        if limit >= cast:
            staff += 1
            fees += call + (minutes + prep) * rate
    return staff * (rooms * (budget - cast * stipend) - rental) - rooms * fees


def solve(data):
    scenes = data["scenes"]
    sessions = data["sessions"]
    coaches = data["coaches"]
    if not scenes or not sessions or not coaches:
        return 0
    if len(scenes) == 1:
        return _one(scenes[0], sessions, coaches)

    lengths, rentals = _sessions(sessions)
    limits, fees = _coaches(coaches)
    profiles = {}
    total = 0
    for cast, minutes, stipend, budget in scenes:
        key = cast, minutes
        profile = profiles.get(key)
        if profile is None:
            rooms, rental = rentals[bisect_left(lengths, minutes)]
            staff, fixed, variable = fees[bisect_left(limits, cast)]
            # Each rental recurs for every coach and each fee for every room.
            charges = rental * staff + rooms * (fixed + minutes * variable)
            profile = profiles[key] = rooms * staff, charges
        pairs, charges = profile
        total += pairs * (budget - cast * stipend) - charges
    return total
