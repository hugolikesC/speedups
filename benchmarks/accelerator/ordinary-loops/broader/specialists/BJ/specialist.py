"""Count staffed seconds by subtracting idle gaps from the whole booking span.

For valid bookings, sort starts and ends independently. If start number
k + 1 lies after end number k, exactly k reservations have started and
finished by that end. The desk stays idle until the next start. Every
internal gap occurs this way, even with nested or simultaneous bookings.

Two integer sorts avoid creating a pair for every booking on the common
path where the inputs are equal-length lists of valid intervals.
"""

from operator import le


def total(starts, ends):
    paired_lists = (type(starts) is list and type(ends) is list
                    and len(starts) == len(ends))
    if paired_lists and len(starts) <= 1:
        return max(0, ends[0] - starts[0]) if starts else 0

    if paired_lists and all(map(le, starts, ends)):
        arrivals = sorted(starts)
        departures = sorted(ends)
    else:
        # Reject mismatched lengths and omit intervals with no occupied time.
        arrivals = []
        departures = []
        for start, end in zip(starts, ends, strict=True):
            if start < end:
                arrivals.append(start)
                departures.append(end)
        if not arrivals:
            return 0
        arrivals.sort()
        departures.sort()

    upcoming = iter(arrivals)
    staffed = departures[-1] - next(upcoming)
    for start, end in zip(upcoming, departures):
        if start > end:
            staffed -= start - end
    return staffed
