"""Sum shuttle costs with two endpoints and no iteration.

For capacity S, a departure numbered j >= 1 leaves max(P-j*S, 0)
passengers waiting one more interval. Across counts P from 1 through M
it contributes the triangular number of M-j*S whenever j*S <= M.

Write M = q*S+r. Those triangular arguments are r, r+S, ..., r+(q-1)*S.
Summing their squares and first powers gives the following prefix in
passenger-intervals, multiplied by 12 to keep the divisions exact.

    q * ((q-1)*S*((2*q-1)*S + 6*r + 3) + 6*r*(r+1))

Standby is needed precisely when the last group contains 1 through
party passengers. Its fees repeat each S counts, including at the
bounded partial cycles at the two ends.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    _, after, seats = left
    party = after - right[1]
    interval = no[4]
    # The first scenario has start+1 passengers after the reservation.
    start = after - seats
    q, r = divmod(start, seats)

    if r + n <= seats:
        # All scenarios have q full departures before the last group.
        # Its occupancy runs from r+1 through r+n.
        waits = n*q*(seats*(q-1) + 2*r+n+1)//2
        cost = interval*waits
        if r >= party:
            return cost
        count = party-r
        if count > n:
            count = n
        # With y fixed, the extra fee is affine in x.
        first = yes[0]-no[0] + (q+1)*(yes[2]-no[2])
        return cost + count*first + (yes[1]-no[1])*(count*(count-1)//2)

    # Subtract the prefix through start from the prefix through start+n.
    end, tail = divmod(start+n, seats)
    scaled = end*((end-1)*seats*((2*end-1)*seats + 6*tail + 3)
                  + 6*tail*(tail+1))
    if q:
        scaled -= q*((q-1)*seats*((2*q-1)*seats + 6*r + 3) + 6*r*(r+1))
    cost = (scaled//12)*interval

    # For each prefix, cap its partial cycle at the last standby group.
    # Take the difference of the two triangular sums for those groups.
    if r > party:
        r = party
    if tail > party:
        tail = party
    full_hits = (end-q)*party
    hits = full_hits + tail-r
    delayed = (full_hits*(party+1) + (tail-r)*(tail+r+1))//2
    delay = yes[1]-no[1]
    callout = yes[0]-no[0] - delay*(after+1)
    return cost + hits*callout + delayed*delay
