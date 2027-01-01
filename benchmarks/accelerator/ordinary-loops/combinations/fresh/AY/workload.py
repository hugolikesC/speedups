"""Sum the daily peaks in a parcel depot's loading lanes.

Each day starts with all lanes open and empty. In log order, A stages a
batch of packages and L loads a batch onto a truck. C closes a lane for
a truck change and O reopens it. Staging can continue during a closure.
A day's peak is the most packages waiting in any one open lane at any
instant, including just after reopening. An empty log scores zero.
"""

from random import Random


def generate(seed, n):
    """Generate n events in order, using zero-based lane numbers.

    Return the lane count, day numbers, lanes, event codes and batch sizes.
    Gate changes have zero batch size. The final day may be incomplete.
    """
    rng = Random(seed)
    lane_count = rng.randint(3, 8)
    days, lanes, events, amounts = [], [], [], []
    day = 0
    while len(days) < n:
        day += 1
        waiting = [0] * lane_count
        opened = [True] * lane_count
        shift = min(n - len(days), lane_count * rng.randint(5, 12))
        for _ in range(shift):
            lane = rng.randrange(lane_count)
            if rng.randrange(10) < (1 if opened[lane] else 4):
                opened[lane] = not opened[lane]
                event = "O" if opened[lane] else "C"
                amount = 0
            elif opened[lane] and waiting[lane] and rng.randrange(2):
                event = "L"
                amount = rng.randint(1, min(waiting[lane], 18))
                waiting[lane] -= amount
            else:
                event = "A"
                amount = rng.randint(1, 9)
                waiting[lane] += amount
            days.append(day)
            lanes.append(lane)
            events.append(event)
            amounts.append(amount)
    return lane_count, days, lanes, "".join(events), amounts


def total(lane_count, days, lanes, events, amounts):
    current = None
    result = peak = 0
    for day, lane, event, amount in zip(days, lanes, events, amounts):
        if day != current:
            result += peak
            peak = 0
            current = day
            waiting = [0] * lane_count
            opened = [True] * lane_count
        if event == "A":
            waiting[lane] += amount
        elif event == "L":
            waiting[lane] -= amount
        else:
            opened[lane] = event == "O"
        # Other open lanes have already contributed their current counts.
        if opened[lane] and waiting[lane] > peak:
            peak = waiting[lane]
    return result + peak


def check(lane_count, days, lanes, events, amounts):
    """Reconstruct each lane's balance and last gate instruction from its log."""
    peaks = {}
    for i, day in enumerate(days):
        if i == 0 or day != days[i - 1]:
            start = i
        history = [j for j in range(start, i + 1) if lanes[j] == lanes[i]]
        gate = next((events[j] for j in reversed(history) if events[j] in "CO"), "O")
        if gate == "O":
            staged = sum(amounts[j] for j in history if events[j] == "A")
            loaded = sum(amounts[j] for j in history if events[j] == "L")
            peaks[day] = max(peaks.get(day, 0), staged - loaded)
    return sum(peaks.values())
