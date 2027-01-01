"""Find the checkpoint shuttle's net delay in seconds.

The longer approach has at most nine legs. After those legs the shuttle
must be on a circuit, even if it joined much earlier. Any checkpoint on
that circuit can mark a full trip because its ID includes direction.
Each trip has two equal halves of at most fourteen legs. Checking for
return every two legs therefore finds the period without a visited table.
Including the final partial trip, at most 9 + 28 + 27 legs are read.
"""


def total(n, initial, links, seconds):
    state = initial
    delay = 0
    approach_limit = 9
    trip_limit = 2 * 14
    if n > approach_limit + trip_limit:
        for _ in range(approach_limit):
            delay += seconds[state]
            state = links[state]

        anchor = state
        trip_delay = 0
        for length in range(2, trip_limit + 1, 2):
            middle = links[state]
            trip_delay += seconds[state] + seconds[middle]
            state = links[middle]
            if state == anchor:
                break
        else:
            raise ValueError("Expected a return to the checkpoint")

        trips, n = divmod(n - approach_limit, length)
        delay += trips * trip_delay

    # Short runs and the final partial trip both start at the current state.
    for _ in range(n):
        delay += seconds[state]
        state = links[state]
    return delay
