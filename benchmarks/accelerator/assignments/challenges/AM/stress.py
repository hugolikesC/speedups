"""Fixed assignment blocks with independently derived integer rows."""


def cases():
    return (
        (
            "edgeswap",
            "edge,edge_=edge_,edge+1",
            ("edge_", "edge"),
            (
                (0, 1, 1),
                (1, 0, 0),
            ),
        ),
        (
            "dailytotals",
            "due_+=due__\n"
            "due__-=due_\n"
            "due+=due_ - due__\n"
            "due_*=-3",
            ("due__", "due", "due_"),
            (
                (0, 0, -1, 0),
                (1, 1, 2, 0),
                (-3, 0, -3, 0),
            ),
        ),
        (
            "racknumbers",
            "rack_1_, rack1_ = 2*(rack1 - rack_1_) + rack_1, (rack_1_ - rack_1)*-2\n"
            "rack1 = rack_1_ - rack1_ + rack1\n"
            "rack_1, rack_1_ = rack_1 + rack1_, rack1 + rack_1_ - 7",
            ("rack_1_", "rack_1", "rack1_", "rack1"),
            (
                (-2, 0, 0, 5, -7),
                (-2, 3, 0, 0, 0),
                (-2, 2, 0, 0, 0),
                (0, -1, 0, 3, 0),
            ),
        ),
        (
            "rateoffset",
            "rate__ *= (1000000 * 1000000 * 1000000 * 100"
            " - 1000000 * 1000000 * 500000 * 200 + 1000000)\n"
            "credit_ = (1000000 - 999999) * credit + rate__ - 1000000\n"
            "rate_ = credit_ - rate__ + 999999\n"
            "credit = rate_ - credit + 1",
            ("credit_", "rate__", "rate_", "credit"),
            (
                (0, 1000000, 0, 1, -1000000),
                (0, 1000000, 0, 0, 0),
                (0, 0, 0, 1, -1),
                (0, 0, 0, 0, 0),
            ),
        ),
        (
            "casefold",
            "x__, X__, x_, X_ = X_, x__, X__, x_\n"
            "X_ -= -8\n"
            "x_ = -3 * (X__ - (x__ - 4)) + x_",
            ("X_", "x_", "x__", "X__"),
            (
                (0, 1, 0, 0, 8),
                (3, 0, -3, 1, -12),
                (1, 0, 0, 0, 0),
                (0, 0, 1, 0, 0),
            ),
        ),
        (
            "tenbays",
            "bay0_, bay1_, bay2_, bay3_, bay4_, bay5_, bay6_, bay7_, bay8_, bay9_"
            " = bay9_ + 1, bay0_, bay1_, bay2_, bay3_, bay4_, bay5_, bay6_, bay7_, bay8_\n"
            "bay9_, bay0_ = bay0_ - bay9_, bay9_ + bay0_\n"
            "bay4_ += bay4_ - bay5_\n"
            "bay7_ *= 0",
            ("bay9_", "bay8_", "bay7_", "bay6_", "bay5_",
             "bay4_", "bay3_", "bay2_", "bay1_", "bay0_"),
            (
                (1, -1, 0, 0, 0, 0, 0, 0, 0, 0, 1),
                (0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, -1, 2, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
                (1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1),
            ),
        ),
        (
            "untouched",
            "end___ = end_ * (2 - 5) + 2 * end__ - 3\n"
            "end__ = (end___ + 3) - (end__ - end_)\n"
            "end_, end = end___ - 2*end__, end_ + end\n"
            "end___ *= -1",
            ("end___", "end_", "end", "end__", "end__2_"),
            (
                (0, 3, 0, -2, 0, 3),
                (0, 1, 0, 0, 0, -3),
                (0, 1, 1, 0, 0, 0),
                (0, -2, 0, 1, 0, 0),
                (0, 0, 0, 0, 1, 0),
            ),
        ),
        (
            "shiftledger",
            "units_, spare_ = spare_ + units_, units_ - spare_\n"
            "total_ += units_\n"
            "ticks__ += 1\n"
            "boxed__ *= (3 - 1)\n"
            "boxed__, units_ = boxed__ + units_, boxed__ - spare_\n"
            "total_ -= boxed__\n"
            "spare_ += units_\n"
            "units_ = (units_ - spare_) * -2\n"
            "ticks__, total_ = total_ + ticks__, total_ - ticks__\n"
            "boxed__ -= spare_\n"
            "spare_ *= 0\n"
            "units_, spare_, boxed__ = boxed__ + units_, units_ - boxed__, spare_ + 4",
            ("units_", "boxed__", "spare_", "ticks__", "total_"),
            (
                (3, 0, -1, 0, 0, 0),
                (0, 0, 0, 0, 0, 4),
                (1, 0, -3, 0, 0, 0),
                (0, -2, 0, 1, 1, 1),
                (0, -2, 0, -1, 1, -1),
            ),
        ),
    )
