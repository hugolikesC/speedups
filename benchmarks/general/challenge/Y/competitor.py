"""Dispatch synchronized notifications using a compiled slot projection."""

from bisect import bisect_right
from itertools import accumulate, compress, repeat
from math import isqrt
from operator import itemgetter


def _start(kind, raw, origin):
    if kind == "frames":
        rule = tuple(accumulate(raw))
        delay = rule[0]
    elif kind == "levels":
        rule = raw
        delay = rule
    else:
        rule = raw
        delay = rule[1] // rule[0] + 1
    return (rule, origin, 0), origin + delay


def competitor(payload):
    kind, initial, rows = payload
    n = len(initial)
    if not n:
        return (), ()

    # Only the initial cohort shares tracks. Replacements get independent
    # tracks, so each split is permanent and no free list is needed.
    index = {}
    keys, owners, members, tracks, due = [], [], [], [], []
    for key, raw in initial:
        j = index.get(raw)
        if j is None:
            j = index[raw] = len(tracks)
            track, deadline = _start(kind, raw, 0)
            tracks.append(track)
            due.append(deadline)
            members.append([])
        keys.append(key)
        owners.append(j)
        members[j].append(key)
    del index

    packed = len(tracks) * 2 <= n
    if packed:
        project = itemgetter(*owners)
        values = [None] * len(tracks)
    else:
        tracks = [tracks[i] for i in owners]
        due = [due[i] for i in owners]
        del members, owners

    levels = kind == "levels"
    frames = kind == "frames"
    events = []
    now = 0
    wake = min(due)
    for row, (delta, edit) in enumerate(rows):
        now += delta
        if now >= wake:
            if packed:
                changed = [False] * len(tracks)
                count = 0
            for j, deadline in enumerate(due):
                if now < deadline:
                    continue
                rule, start, old = tracks[j]
                age = now - start
                if levels:
                    state = (isqrt(8 * (age // rule) + 1) - 1) // 2
                    due[j] = start + rule * (state + 1) * (state + 2) // 2
                    notice = (state,) if state == old + 1 else tuple(range(old + 1, state + 1))
                elif frames:
                    phase = age % rule[-1]
                    state = bisect_right(rule, phase)
                    due[j] = now + rule[state] - phase
                    if state == old:
                        continue
                    notice = state
                else:
                    usage, stock, pack = rule
                    demand = age * usage - stock
                    state = (demand + pack - 1) // pack
                    balance = state * pack - demand
                    due[j] = now + balance // usage + 1
                    notice = (pack * (state - old), balance)
                tracks[j] = rule, start, state
                if packed:
                    changed[j] = True
                    values[j] = notice
                    single = j
                    count += 1
                else:
                    events.append((row, keys[j], notice))
            wake = min(due)
            if packed and count:
                if count == 1:
                    events.extend(zip(repeat(row), members[single], repeat(values[single])))
                elif count == len(tracks):
                    events.extend(zip(repeat(row), keys, project(values)))
                else:
                    # A separate mask preserves frame zero as a real notice.
                    mask = project(changed)
                    events.extend(zip(repeat(row), compress(keys, mask),
                                      compress(project(values), mask)))

        if edit is not None:
            pos, key, raw = edit
            track, deadline = _start(kind, raw, now)
            keys[pos] = key
            if packed:
                j = owners[pos]
                if len(members[j]) == 1:
                    members[j][0] = key
                    tracks[j] = track
                    due[j] = deadline
                else:
                    owners[pos] = len(tracks)
                    tracks.append(track)
                    due.append(deadline)
                    if 2 * len(tracks) > n:
                        packed = False
                        tracks = [tracks[i] for i in owners]
                        due = [due[i] for i in owners]
                        del members, owners, values, project
                    else:
                        members[j] = [k for k, i in zip(keys, owners) if i == j]
                        members.append([key])
                        values.append(None)
                        project = itemgetter(*owners)
            else:
                tracks[pos] = track
                due[pos] = deadline
            if deadline < wake:
                wake = deadline

    if packed:
        tracks = [tracks[i] for i in owners]
    final = tuple((key, now - start, state) for key, (_, start, state) in zip(keys, tracks))
    return tuple(events), final
