"""Count same-day lab work by removing full weeks from both staffing periods.

Adding 21 days extends the first crew's turn by seven days and the second
crew's by fourteen. Neither crew's starting weekday changes. The leftover
plan has at most six days for the first crew and fourteen for the second.
"""


def total(n, requests, start, old, new):
    if not n:
        return 0
    groups, tail = divmod(n, 21)
    before = [b if b < old else old for b in requests]
    after = [b if b < new else new for b in requests]
    processed = groups * (sum(before) + 2 * sum(after))
    if tail:
        early = tail // 3
        if early:
            processed += sum((before * 2)[start:start + early])
        rotation = (start + early) % 7
        processed += sum((after * 3)[rotation:rotation + tail - early])
    return processed
