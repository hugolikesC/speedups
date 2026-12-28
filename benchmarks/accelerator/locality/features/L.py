"""True means at least two of three sampled transitions preserve the first
64 log bytes and the leading request, ignoring ticket numbers. False means
weaker evidence of reuse. New tool bookings can still change many plans.
"""


def group(payload):
    n = len(payload)
    if n < 2:
        return False
    matches = 0
    for i in (1, n // 2, n - 1):
        old_log, _, old_queue = payload[i - 1]
        new_log, _, new_queue = payload[i]
        if old_log[:64] == new_log[:64] and old_queue[0][1] == new_queue[0][1]:
            matches += 1
    return matches >= 2
