"""Count complete intervals with fewer than k timeouts.

Group the possible start minutes by the first timeout on or after them.
If that timeout is at f, this group ends just before f + 1. If the kth
timeout is at t, an interval is valid only when it ends before t. Thus
the group's valid starts end just before min(f + 1, t + 1 - duration).

Use list.index to skip runs of successful readings. The searches visit
disjoint spans, and a queue stores at most k positions for this call.
"""

from collections import deque


def total(readings, duration, k):
    starts = len(readings) - duration + 1
    if starts <= 0 or k <= 0:
        return 0
    if k > duration:
        return starts
    if duration == 1:
        return starts - readings.count(-1)
    if starts == 1:
        return int(readings.count(-1) < k)

    find = readings.index
    count = 0
    left = 0
    try:
        if k == 1:
            # Each uninterrupted run contributes one start per full window.
            while left < starts:
                after = find(-1, left) + 1
                usable = after - left - duration
                if usable > 0:
                    count += usable
                left = after
        else:
            # Store positions just past the timeouts as exclusive bounds.
            recent = deque(maxlen=k)
            add = recent.append
            after = 0
            for _ in range(k - 1):
                after = find(-1, after) + 1
                add(after)
            while left < starts:
                after = find(-1, after) + 1
                add(after)
                right = recent[0]
                limit = after - duration
                if limit >= right:
                    count += right - left
                elif limit > left:
                    count += limit - left
                left = right
    except ValueError:
        # No kth timeout remains, so all unprocessed starts qualify.
        return count + starts - left
    return count
