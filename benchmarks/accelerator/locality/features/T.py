"""True means the last register retains up to 96 bytes starting halfway
through the first, suggesting reuse. False means the sample changed or
was unavailable. A stable middle can hide many revised bookings at the end.
"""


def group(payload):
    if len(payload) < 2:
        return False
    first = payload[0][0]
    last = payload[-1][0]
    start = len(first) // 2
    end = min(start + 96, len(first))
    return start < end and first[start:end] == last[start:end]
