"""Products of two signed rate schedules on integer billing slots."""


def cases():
    # (x+13)(x-k) <= 0 clips to [0,k]. The decreasing line selects
    # x >= k, so exactly one slot receives both special rates.
    n = 10**15
    k = 3*n//5 + 17
    left = ("*", ("if", "<=", 1, 13-k, -13*k, -4, 9),
                 ("if", "<=", 0, -5, 5*k-1, 5, 2))
    left_total = -8*k - 20 + 45*(n-k-1)

    # (2*x-p)(q-x) > 0 starts after m+1/2 and extends past the stop.
    # The line is still positive by one at the final slot. Its exclusive
    # integer stop is n. The two groups have m+1 and n-m-1 slots.
    size = 10**12 + 39
    m = size//4
    p, q = 2*m+1, size+9
    scale = 10**15
    right = ("*", ("if", ">", -2, 2*q+p, -p*q, -3, 6),
                  ("if", ">", 0, -scale, scale*(size-1)+1, 8, -7))
    right_total = 48*(m+1) - 24*(size-m-1)

    # Equality picks exactly 0 and end-1. The line turns negative
    # immediately before end-2. In order the groups are the first slot,
    # the end-3 interior slots, the penultimate slot and the last slot.
    end = 10**15 - 7
    edges = ("*", ("if", "==", 1, 1-end, 0, -13, 7),
                  ("if", "<", 0, -scale, scale*(end-2)-1, -6, 5))
    edges_total = -65 + 35*(end-3) - 42 + 78

    return (
        ("leftclip", n, left, left_total),
        ("rightclip", size, right, right_total),
        ("bookends", end, edges, edges_total),
    )
