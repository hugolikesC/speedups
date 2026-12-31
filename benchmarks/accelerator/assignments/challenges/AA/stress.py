"""Valid assignment blocks with cancellation inside and across updates."""


def cases():
    return (
        (
            "distribute",
            "base += 3 * (fee - 4) - (fee * 3 - 13)",
            ("base", "fee"),
            ((1, 0, 1), (0, 1, 0)),
        ),
        (
            "exchange",
            "delta = right - left\n"
            "left, right = left + delta, left\n"
            "delta -= left - right",
            ("left", "right", "delta"),
            ((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 0)),
        ),
        (
            "wide",
            "units = (1000000*1000000*1000000*1000000 + 1)*(units - 3)"
            " - 1000000*1000000*1000000*(1000000*units - 3*1000000)\n"
            "loss += units - (units - 3)",
            ("units", "loss"),
            ((1, 0, -3), (0, 1, 3)),
        ),
        (
            "negatives",
            "gross -= -2 * (sales - credit + 3)\n"
            "sales += (credit - 3) * 2 - sales\n"
            "due, credit = gross - 2 * (sales - credit + 3), sales - 2 * (credit - 3)\n"
            "gross += -1 * (due - 7)",
            ("gross", "credit", "sales", "due"),
            ((0, 2, 0, 0, 1), (0, 0, 0, 0, 0), (0, 2, 0, 0, -6), (1, -4, 2, 0, 12)),
        ),
        (
            "boundaries",
            "east, west = 1000000 * (east - west + 1), -1000000 * (west - east - 1)\n"
            "net += 999999 * east - west * 999999\n"
            "west -= east\n"
            "east *= (1 - 2)",
            ("east", "west", "net"),
            ((-1000000, 1000000, 0, -1000000), (0, 0, 0, 0), (0, 0, 1, 0)),
        ),
        (
            "factors",
            "width *= 1000000 * (999999 + 1) - 1000000 * 1000000\n"
            "height += 5 - -2 * (width - 1)\n"
            "margin, height = height - 3, margin + width - (height - height)",
            ("width", "height", "margin"),
            ((0, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0)),
        ),
        (
            "ledger",
            "net = sent - back\n"
            "reserve += 2 * net - 3\n"
            "sent += reserve\n"
            "back += reserve\n"
            "net -= sent - back\n"
            "total += sent + back - 2 * reserve\n"
            "sent, back = back - reserve, sent - reserve\n"
            "reserve -= 2 * (back - sent) - 3\n"
            "total -= sent + back\n"
            "net = back - sent + total\n"
            "reserve, total = reserve + net, total - net\n"
            "net -= reserve + total",
            ("sent", "back", "net", "reserve", "total"),
            (
                (0, 1, 0, 0, 0, 0),
                (1, 0, 0, 0, 0, 0),
                (1, -1, 0, -1, 0, 0),
                (1, -1, 0, 1, 1, 0),
                (-1, 1, 0, 0, 0, 0),
            ),
        ),
        (
            "cascade",
            "a0, a1, a2, b0, b1, b2, c0, c1, c2, net_gap = "
            "a1, a2, a0, b1, b2, b0, c1, c2, c0, net_gap - (a0 + b0 + c0)\n"
            "a0, b0, c0 = a0 - b0, b0 - c0, c0 - a0\n"
            "net_gap += a2 + b2 + c2 + a0 + b0 + c0\n"
            "a1 += (b0 + c0) * 3\n"
            "b1 -= (a0 + c0) * 2\n"
            "c1 = (a0 + b0) - (a0 + b0 + c0)",
            ("a0", "a1", "a2", "b0", "b1", "b2", "c0", "c1", "c2", "net_gap"),
            (
                (0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 0),
                (0, -3, 1, 0, 3, 0, 0, 0, 0, 0, 0),
                (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0),
                (0, 0, 0, 0, 2, 1, 0, -2, 0, 0, 0),
                (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
                (0, -1, 0, 0, 0, 0, 0, 1, 0, 0, 0),
                (0, 1, 0, 0, 0, 0, 0, -1, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
            ),
        ),
    )
