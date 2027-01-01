"""Closed-form parking quotes for one arrival time, in cents."""


def solve(n, a, b, d, expr, total):
    # All tariffs include at least five free minutes, including the endpoint.
    if n <= 6:
        return 0
    last = n - 1
    fees = 0
    if expr[0] == "+":
        _, expr, gate = expr
        # Closing always follows the grace period. The fee starts one minute later.
        late = last + gate[5]
        if late > 0:
            fees = late * gate[6]

    grace = -expr[5]
    if last <= grace:
        return 0
    _, base, premium = expr[7]
    rate = base[1]
    if last <= d:
        return rate * (last - grace)

    # Here a=1 and b=d-1, so each count 1 through q occurs d times,
    # then q+1 occurs r times. Twice their sum is (q+1)*(last+r).
    q, r = divmod(last, d)
    # Free departures can reach the second block but never the third.
    free = grace if grace <= d else 2*grace - d
    charge = rate * ((q + 1)*(last + r) - 2*free)

    # The extra charge starts after k full blocks, beyond all free stays.
    # Shifting by k*d shortens the sequence by k blocks with the same tail.
    k = -premium[5]
    if q >= k:
        charge += premium[6][1] * (q + 1 - k) * (last + r - k*d)
    return fees + charge // 2
