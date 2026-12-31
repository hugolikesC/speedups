"""Cumulative transaction report for a ticket desk's two daily files."""

NAMES = ("sales", "refunds", "later_sales", "later_refunds",
         "entries", "face_cents", "fee_cents", "payout_cents")

SOURCE = (
    "entries += sales + refunds\n"
    "face_cents += 1750 * (sales - refunds)\n"
    "fee_cents += 9 * (sales + refunds) + 40\n"
    "payout_cents = face_cents - fee_cents\n"
    "sales, refunds, later_sales, later_refunds = later_sales, later_refunds, sales + 3, refunds"
)


def generate(seed):
    sales = 4 + (17 * seed + 7) % 49
    refunds = (11 * seed + 2) % 17
    later_sales = 12 + (29 * seed + 9) % 89
    later_refunds = (3 * seed + 1) % 13
    return sales, refunds, later_sales, later_refunds, 0, 0, 0, 0


def direct(state, ticks):
    sales, refunds, later_sales, later_refunds, entries, face_cents, fee_cents, payout_cents = state
    for _ in range(ticks):
        entries += sales + refunds
        face_cents += 1750 * (sales - refunds)
        fee_cents += 9 * (sales + refunds) + 40
        payout_cents = face_cents - fee_cents
        sales, refunds, later_sales, later_refunds = later_sales, later_refunds, sales + 3, refunds
    return sales, refunds, later_sales, later_refunds, entries, face_cents, fee_cents, payout_cents
