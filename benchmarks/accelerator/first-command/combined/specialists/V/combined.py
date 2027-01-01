"""Warehouse retrieval seconds and occupied pallet-minutes."""


def solve_curve(data):
    n, (_, handle, trip) = data
    extra = trip[3]
    _, startup, (_, ride, _) = trip[6]
    # Each bay costs at least the cart travel time plus handling.
    # Walking adds extra seconds per bay up to and including the tie.
    walked = min(n, startup // extra)
    travel = ride * n * (n + 1) // 2
    premium = extra * walked * (walked + 1) // 2
    return n * handle + travel + premium + (n - walked) * startup


def solve_rounded(data):
    n, a, b, d, c = data
    # The offset already rounds partial pallets up. Each occupied
    # pallet costs c[2] minutes, with no other charges.
    spaces = 0
    while n:
        whole, a = divmod(a, d)
        initial, b = divmod(b, d)
        spaces += n * initial + whole * n * (n - 1) // 2

        # Residual pallet j contributes floor((a*n+b-d*j)/a) intervals.
        # Reverse j=1..h to obtain the same sum with a smaller divisor.
        # Starting capacity is at most 48. If a is zero then h is zero.
        h, b = divmod(a * n + b, d)
        if not h:
            break
        n, a, d = h, d, a
    return spaces * c[2]
