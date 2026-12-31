"""Closed answers for discarded fields, simultaneous reads and large totals."""

from math import comb


def cases():
    end = 10**15
    scale = 10**6

    handoff = (
        (0, 0, 0, 0, 0),
        (2, 0, 0, 0, -11),
        (-3, 1, 0, 0, 0),
        (0, 0, 1, 1, 0),
    )
    expire = (
        (0, 0, 0, 0, 0, 0),
        (scale, 0, 0, 0, 0, 0),
        (0, scale, 0, 0, 0, 0),
        (0, 0, -scale, 0, 0, 0),
        (0, 1, 0, 0, 1, -3),
    )
    deposit = (
        (0, 0, 0, 0),
        (scale, 0, 0, 0),
        (0, scale, 1, 9223),
    )
    debit = ((0, 1, -7000), (1, 0, -13000))

    # The first field is consumed once. Each later field accumulates
    # the preceding one, so the successive totals form Pascal's triangle.
    cascade = tuple(
        tuple(int(i > 0 and j in (i - 1, i)) for j in range(17))
        for i in range(16)
    )
    cascade_end = (0,) + tuple(-11 * comb(end - 1, k) for k in range(15))

    start = ((1, 0, 0, 0), (0, 1, 0, 0), (1, 0, 0, 0))
    accrue = ((1, 0, 0, 0), (0, 1, 0, 0), (1, 0, 1, 0))
    close = ((1, 0, 0, 3), (0, 1, -1, 0), (0, 0, 0, 0))
    batch = (start,) + (accrue,) * 14 + (close,)
    periods = (end - 1) // 16
    rate = 5 + 3 * periods
    debited = 15 * (5 * periods + 3 * periods * (periods - 1) // 2)

    balance = (
        (0, 1, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 0),
        (scale, -scale, 1, 0, 0, 0),
        (0, 0, scale, 1, 0, 0),
        (0, 0, 0, 0, 0, 0),
    )

    zero = (0,) * 5
    load = (
        (0, 0, 0, 0, 999983),
        (0, 1, 0, 0, 0),
        (0, 0, 1, 0, 0),
        (0, 0, 0, 1, 0),
    )
    shift = (zero, (scale, 0, 0, 0, 0), (0, -scale, 0, 0, 0),
             (0, 0, scale, 0, 0))
    post = ((0, 0, 0, 1, 0), zero, zero, zero)
    clear = (zero,) * 4
    reopen = (load, shift, shift, shift, post, clear)

    return (
        ("handoff", (37, -8, 5, 12), (handoff,), 1, (0, 63, -119, 17)),
        ("expiredscale", (scale, -13, 5, 7, 29), (expire,), 4,
         (0, 0, 0, 0, scale**2 + 4)),
        ("deposit", (372, 36854, 775807), (deposit,), end,
         (0, 0, 2**63 - 1)),
        ("alternatingdebit", (-2807, -8808), (debit,), 922337203685477,
         (-2**63, -2**63 + 1)),
        ("cascade", (-11,) + (0,) * 15, (cascade,), end, cascade_end),
        ("closingbatch", (5, 17, -83), batch, end - 1,
         (rate, 17 - debited, 15 * rate)),
        ("counterbalance", (10, 8, -scale, 23, 900), (balance,), end - 1,
         (8, 10, scale, 23 - scale**2, 0)),
        ("reopened", (71, -4, 99, 0), reopen, end, (0, 0, 0, -999983 * scale**3)),
    )
