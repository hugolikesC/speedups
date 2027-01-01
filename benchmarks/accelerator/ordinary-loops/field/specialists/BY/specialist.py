"""Total unbooked room-nights in one pass over the paired daily logs.

Each departure adds a free room and each arrival uses one. Stream the
daily differences through a running sum so each evening's free count
goes straight into the total without storing a list of daily balances.
"""

from itertools import accumulate
from operator import sub


def total(rooms, opening, arrivals, departures):
    free = rooms - opening
    changes = map(sub, departures, arrivals)
    # accumulate emits its initial value before the first evening.
    return sum(accumulate(changes, initial=free)) - free
