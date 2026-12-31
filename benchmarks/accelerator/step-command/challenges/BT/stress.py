"""Analytic controls for simultaneous affine projections and resets."""


def cases():
    horizon = 10**15

    # One initial adjustment, then a constant credit. Split the target
    # into quotient and remainder so the final amount is exactly MaxInt64.
    credits, extra = divmod(2**63 - 1, 9224)
    # Here one extra half-period debits the last replenished amount.
    debits, remainder = divmod(2**63, 18448)

    # In the drifting projection the sum of the first two fields grows
    # by a million per step. The final map reads the preceding sum.
    previous = 15 + (horizon - 1) * 1000000

    # Sixteen daily batches overwrite a rolling sixteen-slot history.
    batches = (71, -5, 92, 11, 0, 18, -39, 1000000,
               -1000000, 31, -7, 90, 8, 21, 13, -17)
    shift = tuple(tuple(int(col == row - 1) for col in range(16)) + (0,)
                  for row in range(1, 16))
    register = tuple(((0,) * 16 + (batch,),) + shift for batch in batches)
    count = horizon - 3

    return (
        (
            "oblique",
            (11, -3, 4),
            (((2, -4, 2, 3), (1, -2, 1, 4), (1, -2, 1, 5)),),
            2,
            (45, 25, 26),
        ),
        (
            "partialreset",
            (5, 11, -9),
            (((0, 0, 0, 0), (1, 0, 0, 0), (0, 1, 1, 0)),
             ((0, 1, 0, 3), (0, 0, 0, -2), (0, 0, 1, 0)),
             ((1, 0, 0, -3), (0, 0, 0, 7), (0, 1, 1, 0))),
            5,
            (8, -2, 7),
        ),
        (
            "creditlimit",
            (12000, extra - 12000),
            (((1, 1, 0), (0, 0, 9224)),),
            credits + 1,
            (2**63 - 1, 9224),
        ),
        (
            "debitlimit",
            (17000, 17000 + remainder),
            (((1, -1, 0), (1, 0, 0)), ((1, 0, 0), (0, 0, 18448))),
            2 * debits + 1,
            (-(2**63), -(2**63) + 18448),
        ),
        (
            "lastsquare",
            (0, 0, -200),
            (((1, 0, 0, 1), (1, 1, 0, 0), (1, 2, 0, 0)),),
            horizon,
            (horizon, horizon * (horizon - 1) // 2, (horizon - 1)**2),
        ),
        (
            "movingprojection",
            (35, -20, 91),
            (((3, 3, 0, 1000000), (-2, -2, 0, 0), (1, 1, 0, 0)),),
            horizon,
            (3 * previous + 1000000, -2 * previous, previous),
        ),
        (
            "equalbalances",
            (-31, 43, 43),
            (((1, 1000000, -1000000, 0), (0, 1, 0, 1), (0, 0, 1, 1)),),
            horizon,
            (-31, 43 + horizon, 43 + horizon),
        ),
        (
            "register",
            tuple(range(16)),
            register,
            count,
            tuple(batches[(count - 1 - j) % 16] for j in range(16)),
        ),
    )
