"""Exact controls for accumulated totals near and beyond signed 64-bit limits."""

from math import comb


def _diagonal(factor):
    return tuple(
        tuple(factor if i == j else 0 for j in range(16)) + (0,)
        for i in range(16)
    )


def cases():
    limit = 1 << 63
    horizon = 10**15
    batches = horizon // 3
    days = horizon - 2
    pairs, triples, groups = comb(days, 2), comb(days, 3), comb(days, 4)
    bins = (1 << 18,) * 16
    readout = (
        (-1,) * 16 + (-1,),
        (1,) * 16 + (-1,),
        (-1,) * 16 + (0,),
        (1,) * 16 + (0,),
    ) + _diagonal(1)[4:]
    restock = ((0,) * 16 + (1 << 18,),) * 16

    return (
        (
            "creditlimit",
            (65535,),
            (((1, 65536),),),
            (1 << 47) - 1,
            (limit - 1,),
        ),
        (
            "debitlimit",
            (-24576, 8192),
            (
                ((1, -1, 0), (0, -1, 0)),
                ((1, 3, 0), (0, -1, 0)),
            ),
            (1 << 49) - 1,
            (-limit, -8192),
        ),
        (
            "lanetotals",
            (7, 11, 13, 31),
            ((
                (1, 0, 0, 0, 3000),
                (0, 1, 0, 0, 3200),
                (0, 0, 1, 0, 3100),
                (1, 1, 1, 0, 9300),
            ),),
            horizon,
            (7 + 3000 * horizon, 11 + 3200 * horizon,
             13 + 3100 * horizon, 31 + 9300 * horizon),
        ),
        (
            "latecorrection",
            (11, 19, -7, 0),
            (
                (
                    (1, 0, 0, 0, 0),
                    (0, 1, 0, 0, 0),
                    (0, 0, 1, 0, 0),
                    (1, 1, 1, 0, 0),
                ),
                (
                    (1, 0, 0, 0, 18000),
                    (0, 1, 0, 0, 17000),
                    (0, 0, 1, 0, 0),
                    (0, 0, 0, 1, 0),
                ),
                (
                    (1, 0, 0, 0, 0),
                    (0, 1, 0, 0, 0),
                    (0, 0, 1, 0, -14000),
                    (0, 0, 0, 1, 0),
                ),
            ),
            horizon,
            (11 + 18000 * batches, 19 + 17000 * batches,
             -7 - 14000 * batches, 23 + 21000 * batches),
        ),
        (
            "cascadedtotals",
            (5, -3, 11, -7),
            ((
                (1, 0, 0, 0, 9),
                (2, 1, 0, 0, 0),
                (0, 1, 1, 0, 0),
                (0, 0, -4, 1, 0),
            ),),
            days,
            (5 + 9 * days,
             -3 + 10 * days + 18 * pairs,
             11 - 3 * days + 10 * pairs + 18 * triples,
             -7 - 44 * days + 12 * pairs - 40 * triples - 72 * groups),
        ),
        (
            "matchedflows",
            (999983, 999983, 7, -13),
            ((
                (1, 0, 0, 0, 0),
                (0, 1, 0, 0, 0),
                (1, -1, 1, 0, 0),
                (0, 0, 1, 1, 0),
            ),),
            horizon - 1,
            (999983, 999983, 7, 7 * (horizon - 1) - 13),
        ),
        (
            "lotpipeline",
            (1 << 18, 0, 0, 0, 0, 0),
            ((
                (1, 0, 0, 0, 0, 0, 0),
                (65536, 0, 0, 0, 0, 0, 0),
                (0, 65536, 0, 0, 0, 0, 0),
                (0, 0, 4096, 0, 0, 0, 0),
                (0, 0, -4096, 0, 0, 0, 0),
                (0, 0, 0, 1, -1, 0, 0),
            ),),
            4,
            (1 << 18, 1 << 34, 1 << 50, 1 << 62, -(1 << 62), limit),
        ),
        (
            "sixteenbins",
            bins,
            (_diagonal(65536), _diagonal(65536), _diagonal(512), readout, restock),
            4,
            (-limit - 1, limit - 1, -limit, limit) + (1 << 59,) * 12,
        ),
    )
