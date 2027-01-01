"""Price chute transfers by following the lane to its return credit.

Only the last chute on a generated lane has a negative fee. Its link
points to the first chute of the repeated circuit, even when the feeder
is empty. One pass to that credit suffices to price any number of laps.
"""


def total(n, initial, links, fees):
    if n == 0:
        return 0

    # Include the initial chute so it can be the circuit entrance. Cancel
    # its fee once for free placement. Subsequent arrivals pay normally.
    visits = n + 1
    chute = initial
    balance = -fees[initial]
    path = []
    before = []
    while True:
        path.append(chute)
        before.append(balance)
        fee = fees[chute]
        balance += fee
        if len(path) == visits:
            return balance
        if fee < 0:
            break
        chute = links[chute]

    entrance = path.index(links[chute])
    laps, tail = divmod(visits - entrance, len(path) - entrance)
    # The prefix through the partial lap already includes the feeder.
    return before[entrance + tail] + laps * (balance - before[entrance])
