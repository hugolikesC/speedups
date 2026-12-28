"""Dispatch ordered notifications with a scan or an adaptive deadline queue."""

from bisect import bisect_right
from heapq import heapify, heappop, heappush
from itertools import accumulate, compress, repeat
from math import inf, isqrt
from operator import itemgetter


def _start(kind, raw, now):
    if kind == "frames":
        rule = raw, tuple(accumulate(raw))
        deadline = now + raw[0] if len(raw) > 1 else inf
    elif kind == "levels":
        rule = raw
        deadline = now + raw
    else:
        usage, stock, pack = raw
        period, remainder = divmod(pack, usage)
        # Absolute coverage before any purchases. An integral period allows
        # a single purchase to advance the deadline without another division.
        rule = usage, stock + now * usage, pack, 0 if remainder else period
        deadline = now + stock // usage + 1
    return (rule, now, 0), deadline


def _queue(due):
    heap = [(at, i) for i, at in enumerate(due) if at != inf]
    heapify(heap)
    return heap


def improved(payload):
    kind, initial, rows = payload
    n = len(initial)
    if not n:
        return (), ()
    frames = kind == "frames"
    levels = kind == "levels"
    keys, owners, members, raws, tracks, due = [], [], [], [], [], []
    recent = {}
    for pos, (key, raw) in enumerate(initial):
        i = recent.get(raw)
        if i is None:
            i = recent[raw] = len(tracks)
            track, at = _start(kind, raw, 0)
            tracks.append(track)
            due.append(at)
            raws.append(raw)
            members.append({})
        members[i][pos] = key
        owners.append(i)
        keys.append(key)

    # A flat layout has one deadline per physical slot, in output order.
    packed = len(tracks) * 2 <= n
    if not packed:
        tracks = [tracks[i] for i in owners]
        due = [due[i] for i in owners]
        del members, owners, raws
        recent = None

    free, unordered = [], set()
    projection = None
    heap = None
    sparse_runs = 0
    sparse_goal = 2
    wake = min(due)
    now = 0
    events = []
    for row, (delta, edit) in enumerate(rows):
        now += delta
        if delta:
            recent = None
        if now >= wake:
            width = len(due)
            depth = width.bit_length()
            if heap is not None:
                # Only current deadlines count. A reset may have scheduled
                # the same physical index at the same instant several times.
                ready = {}
                while heap and heap[0][0] <= now:
                    at, i = heappop(heap)
                    if at == due[i]:
                        ready[i] = at
                        if len(ready) * depth >= width:
                            # Back off if a burst immediately follows indexing.
                            sparse_goal = min(2 * depth, 2 * sparse_goal)
                            heap = None
                            break
            if heap is None:
                candidates = enumerate(due)
            else:
                candidates = ready.items() if packed else sorted(ready.items())

            hits = 0
            if packed:
                notices = [None] * width if heap is None else {}
                changed = 0
            for i, at in candidates:
                if now < at:
                    continue
                hits += 1
                rule, origin, old = tracks[i]
                if levels:
                    state = old + 1
                    following = at + rule * (state + 1)
                    if now < following:
                        notice = (state,)
                    else:
                        age = now - origin
                        state = (isqrt(1 + 8 * (age // rule)) - 1) // 2
                        following = origin + rule * (state + 1) * (state + 2) // 2
                        notice = tuple(range(old + 1, state + 1))
                elif frames:
                    holds, ends = rule
                    state = old + 1
                    if state == len(holds):
                        state = 0
                    following = at + holds[state]
                    if now >= following:
                        phase = (now - origin) % ends[-1]
                        state = bisect_right(ends, phase)
                        following = now + ends[state] - phase
                    notice = state
                else:
                    usage, base, pack, period = rule
                    following = at + period
                    if now < following:
                        state = old + 1
                        notice = (pack, base + state * pack - now * usage)
                    else:
                        debt, balance = divmod(base - now * usage, pack)
                        state = -debt
                        following = now + balance // usage + 1
                        notice = ((state - old) * pack, balance)
                due[i] = following
                if heap is not None:
                    heappush(heap, (following, i))
                if frames and state == old:
                    continue
                tracks[i] = rule, origin, state
                if packed:
                    notices[i] = notice
                    changed += 1
                    single = i
                else:
                    events.append((row, keys[i], notice))

            if packed and changed:
                if changed == 1:
                    if single in unordered:
                        members[single] = dict(sorted(members[single].items()))
                        unordered.remove(single)
                    events.extend(zip(repeat(row), members[single].values(),
                                      repeat(notices[single])))
                else:
                    if heap is not None:
                        recipients = sum(len(members[i]) for i in notices)
                        if recipients * recipients.bit_length() < n:
                            order = sorted(pos for i in notices for pos in members[i])
                            for pos in order:
                                events.append((row, keys[pos], notices[owners[pos]]))
                            notices = None
                        else:
                            expanded = [None] * width
                            for i, notice in notices.items():
                                expanded[i] = notice
                            notices = expanded
                    if notices is not None:
                        if projection is None:
                            projection = itemgetter(*owners)
                        visible = projection(notices)
                        if changed == width - len(free):
                            events.extend(zip(repeat(row), keys, visible))
                        else:
                            # Nonempty tuples and positive frame numbers can
                            # serve as their own selectors. Frame zero cannot.
                            mask = visible
                            if frames and 0 in notices:
                                mask = projection([x is not None for x in notices])
                            events.extend(zip(repeat(row), compress(keys, mask),
                                              compress(visible, mask)))

            if heap is None:
                sparse_runs = sparse_runs + 1 if 2 * hits * depth < width else 0
                if sparse_runs >= sparse_goal:
                    heap = _queue(due)
                    sparse_runs = 0
            elif hits:
                sparse_goal = 2
            wake = min(due) if heap is None else (heap[0][0] if heap else inf)

        if edit is None:
            continue
        pos, key, raw = edit
        keys[pos] = key
        if packed:
            if recent is None:
                recent = {}
            old = owners[pos]
            i = recent.get(raw)
            if i == old:
                members[i][pos] = key
                continue
            del members[old][pos]
            if not members[old]:
                if tracks[old][1] == now:
                    del recent[raws[old]]
                free.append(old)
                unordered.discard(old)
                tracks[old] = raws[old] = None
                due[old] = inf
            if i is not None:
                unordered.add(i)
                members[i][pos] = key
                owners[pos] = i
                projection = None
                continue
            if free:
                i = free.pop()
                raws[i] = raw
            else:
                i = len(tracks)
                tracks.append(None)
                due.append(inf)
                members.append({})
                raws.append(raw)
            members[i][pos] = key
            recent[raw] = i
            if i != old:
                owners[pos] = i
                projection = None
        else:
            i = pos
        tracks[i], at = _start(kind, raw, now)
        due[i] = at
        if at < wake:
            wake = at
        if packed and 2 * (len(tracks) - len(free)) > n:
            tracks = [tracks[j] for j in owners]
            due = [due[j] for j in owners]
            packed = False
            del members, owners, raws, free, unordered
            projection = recent = heap = None
            sparse_runs = 0
            sparse_goal = 2
            wake = min(due)
        elif heap is not None and at != inf:
            heappush(heap, (at, i))
            if len(heap) > 2 * len(due):
                heap = _queue(due)

    if packed:
        tracks = [tracks[i] for i in owners]
    final = tuple((key, now - origin, state)
                  for key, (_, origin, state) in zip(keys, tracks))
    return tuple(events), final
