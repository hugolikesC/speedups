"""How many sustained pressure excursions does a factory monitor flag after suppressing isolated spikes?"""


def solve(seed, n):
    stream = seed
    average = 1000
    pending = 0
    active = 0
    alerts = 0
    duration = 0
    peak = 0
    for sample in range(n):
        stream = (1664525 * stream + 1013904223) % 4294967296
        pressure = 978 + stream // 512 % 45
        if stream % 23 == 0:
            pressure += 92
        delta = pressure - average
        if delta > peak:
            peak = delta
        if active:
            if delta <= 3:
                active = 0
        elif delta > 11:
            pending += 1
            if pending == 2:
                alerts += 1
                active = 1
                pending = 0
        else:
            pending = 0
        duration += active
        average += (delta + 8) // 16
    return alerts, duration, peak, average


def control(seed, n):
    stream = seed
    average = 1000
    state = alerts = duration = peak = 0
    for _ in range(n):
        stream = (1664525 * stream + 1013904223) % 4294967296
        delta = 978 + stream // 512 % 45 - average
        if not stream % 23:
            delta += 92
        average += (delta + 8) // 16
        if delta > peak:
            peak = delta
        if state == 2:
            if delta > 3:
                duration += 1
            else:
                state = 0
        elif delta <= 11:
            state = 0
        elif state:
            state = 2
            alerts += 1
            duration += 1
        else:
            state = 1
    return alerts, duration, peak, average
