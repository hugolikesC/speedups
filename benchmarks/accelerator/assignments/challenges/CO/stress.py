"""Fixed affine steps with independently specified coefficient rows."""


def cases():
    return (
        (
            "turn",
            "place += stride\n"
            "stride *= -1\n"
            "place += stride",
            ("place", "stride"),
            (
                (1, 0, 0),
                (0, -1, 0),
            ),
        ),
        (
            "reflection",
            "edge = 2 * pivot - edge\n"
            "edge += advance\n"
            "edge = 2 * pivot - edge",
            ("edge", "advance", "pivot"),
            (
                (1, -1, 0, 0),
                (0, 1, 0, 0),
                (0, 0, 1, 0),
            ),
        ),
        (
            "snapshot",
            "cursor, echo = cursor + step, cursor\n"
            "step, cursor = -1 * step, cursor + step\n"
            "echo += cursor\n"
            "cursor += 2 * step",
            ("cursor", "step", "echo"),
            (
                (1, 0, 0, 0),
                (0, -1, 0, 0),
                (2, 2, 0, 0),
            ),
        ),
        (
            "movedpivot",
            "left, right = 2 * pivot - right, 2 * pivot - left\n"
            "left += pace + 7\n"
            "right += pace + 7\n"
            "pivot += 3\n"
            "left, right = 2 * pivot - right, 2 * pivot - left",
            ("right", "pivot", "left", "pace"),
            (
                (1, 0, 0, -1, -1),
                (0, 1, 0, 0, 3),
                (0, 0, 1, -1, -1),
                (0, 0, 0, 1, 0),
            ),
        ),
        (
            "changedstride",
            "rise += Rise\n"
            "Rise = (rise - 3) * (1 + 1) - Rise\n"
            "rise += -1 * Rise\n"
            "Rise += rise",
            ("rise", "Rise"),
            (
                (-1, 0, 6),
                (1, 1, 0),
            ),
        ),
        (
            "precision",
            "mark += (1000000 * 1000000 * 1000000 * 10 + 1) * gap "
            "- 1000000 * 1000000 * 1000000 * 10 * gap + 1000000\n"
            "snap = mark\n"
            "mark += -1 * gap + -999999",
            ("mark", "gap", "snap"),
            (
                (1, 0, 0, 1),
                (0, 1, 0, 0),
                (1, 1, 0, 1000000),
            ),
        ),
        (
            "rotation",
            "x0, x1, x2, x3, x4 = x0 + v0, x1 + v1, x2 + v2, x3 + v3, x4 + v4\n"
            "x0, x1, x2, x3, x4, v0, v1, v2, v3, v4 = "
            "x1, x2, x3, x4, x0, v1, v2, v3, v4, v0\n"
            "x0, x1, x2 = x0 + -1 * v0, x1 + -1 * v1, x2 + -1 * v2\n"
            "x3, x4 = x3 + -1 * v3, x4 + -1 * v4\n"
            "v0, v4 = v4 - v0, v4 + v0",
            ("x0", "v0", "x1", "v1", "x2", "v2", "x3", "v3", "x4", "v4"),
            (
                (0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 1, 0, -1, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
                (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0),
            ),
        ),
        (
            "ledger",
            "ticket = 2 * pitch + pad_2 - 4\n"
            "guide += ticket\n"
            "note += guide\n"
            "ticket *= -1\n"
            "pitch, pad_2 = pitch + pad_2, pitch - pad_2\n"
            "guide += ticket\n"
            "note -= guide + pad_2\n"
            "pad_2 *= (2 - 2)\n"
            "pad_2 += pitch + 3\n"
            "ticket += pad_2\n"
            "guide, note = guide + ticket, note - ticket\n"
            "ticket *= (1 - 3)",
            ("guide", "pitch", "pad_2", "ticket", "note"),
            (
                (1, -1, 0, 0, 0, 7),
                (0, 1, 1, 0, 0, 0),
                (0, 1, 1, 0, 0, 3),
                (0, 2, 0, 0, 0, -14),
                (0, 2, 2, 0, 1, -11),
            ),
        ),
    )
