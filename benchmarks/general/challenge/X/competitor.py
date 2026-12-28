"""Online solvers for immutable data and nonnegative 256-bit limit pairs."""

from bisect import bisect_right
from itertools import accumulate


_STOP = 1 << 256


def _pages(data, requests):
    rise, words = data
    n = len(words)
    if not n:
        return ((),) * len(requests)
    sums = tuple(accumulate(words, initial=0))
    replies = []
    floor = ceiling = 0
    for width, height in requests:
        if not floor <= width < ceiling:
            floor, ceiling = 0, _STOP
            breaks = []
            i = 0
            while i < n:
                base = sums[i]
                # The first word is unconditional, even when overwide.
                j = bisect_right(sums, base + width, i + 2) - 1
                if j > i+1:
                    need = sums[j] - base
                    if need > floor:
                        floor = need
                if j < n:
                    need = sums[j+1] - base
                    if need < ceiling:
                        ceiling = need
                breaks.append(j)
                i = j
            lines = tuple(breaks)
            previous = 0
        rows = height // rise or 1
        if rows != previous:
            if rows >= len(lines):
                answer = (lines,)
            else:
                answer = tuple(lines[i:i+rows] for i in range(0, len(lines), rows))
            previous = rows
        replies.append(answer)
    return tuple(replies)


def _drops(costs):
    # First strictly cheaper successor, using the links as a monotone stack.
    n = len(costs)
    link = [n] * n
    for i in range(n-2, -1, -1):
        j = i+1
        cost = costs[i]
        while j < n and costs[j] >= cost:
            j = link[j]
        link[i] = j
    return link


def _jobs(data, requests):
    n = len(data)
    if not n:
        return ((),) * len(requests)
    cpu, mem = zip(*data)
    cx, cy = tuple(accumulate(cpu)), tuple(accumulate(mem))
    min_x, min_y = min(cpu), min(mem)
    ids = tuple(range(n))
    # Initially walk sequentially. Pay for both jump tables only if prior
    # residual walks have already consumed two full passes' worth of visits.
    dx = dy = tuple(range(1, n+1))
    budget = 2*n
    replies = []
    x = y = top_x = top_y = 0
    for a, b in requests:
        if x <= a < top_x and y <= b < top_y:
            replies.append(answer)
            continue
        k = min(bisect_right(cx, a), bisect_right(cy, b))
        x = cx[k-1] if k else 0
        y = cy[k-1] if k else 0
        top_x = top_y = _STOP
        extra = []
        i = k
        if i < n and x + min_x > a:
            top_x = x + min_x
        elif i < n and y + min_y > b:
            top_y = y + min_y
        else:
            while i < n:
                need_x = x + cpu[i]
                if need_x > a:
                    if need_x < top_x:
                        top_x = need_x
                    i = dx[i]
                    continue
                need_y = y + mem[i]
                if need_y > b:
                    if need_y < top_y:
                        top_y = need_y
                    i = dy[i]
                    continue
                extra.append(i)
                x, y = need_x, need_y
                i += 1
                if i < n and x + min_x > a:
                    top_x = min(top_x, x + min_x)
                    break
                if i < n and y + min_y > b:
                    top_y = min(top_y, y + min_y)
                    break
        if dx is dy:
            budget -= i-k
            if budget <= 0:
                dx, dy = _drops(cpu), _drops(mem)
        answer = ids[:k]
        if extra:
            answer += tuple(extra)
        replies.append(answer)
    return tuple(replies)


def _pulses(data, requests):
    replies = []
    low = high = base = stop = 0
    for reset, trigger in requests:
        if not (low <= reset < high and base <= trigger < stop):
            starts = []
            low = base = valley = 0
            high = stop = _STOP
            armed = True
            for i, level in enumerate(data):
                if armed:
                    if level > trigger:
                        starts.append(i)
                        if level < stop:
                            stop = level
                        # A later rearm is fine if it precedes this start.
                        if valley > low:
                            low = valley
                        armed = False
                    else:
                        if level > base:
                            base = level
                        if level < valley:
                            valley = level
                elif level <= reset:
                    armed = True
                    valley = level
                elif level < high:
                    high = level
            answer = tuple(starts)
        replies.append(answer)
    return tuple(replies)


def competitor(payload):
    op, data, requests = payload
    if op == "pages":
        return _pages(data, requests)
    if op == "jobs":
        return _jobs(data, requests)
    if op == "pulses":
        return _pulses(data, requests)
    raise ValueError(op)
