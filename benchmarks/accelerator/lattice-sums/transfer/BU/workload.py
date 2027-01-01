"""Model backlog charges while two stock projections deplete a powder bin.

The measured and reference balances start with different partial lots.
Each production cycle draws a fixed mass in milligrams. The reference
starts higher but assumes a slightly heavier draw. Cycle x is the review
after x draws, starting at zero. The simulation lets unmet orders accrue
as negative stock without scheduling any deliveries.

Floor division by the mass of a ten-kilogram lot gives the signed balances
in lots. With less than one lot initially, negating the measured balance
gives the whole lots needed to clear the backlog, rounding any shortage up.
Each review costs a few simulated cents per missing lot. If the two lot
counts disagree, add a reconciliation fee and a premium per missing lot.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    lot = 10_000_000
    stock = rng.randint(1_000_000, 3_500_000)
    lead = rng.randint(3_600_000, 4_400_000)
    # A draw coprime to the lot visits all ten million remainders.
    draw = 10 * rng.randint(250_000, 319_999) + rng.choice((1, 3, 7, 9))
    drift = rng.randint(25, 37)
    measured = (-draw, stock, lot)
    planned = (-draw - drift, stock + lead, lot)

    # The projections cross at lead / drift cycles. For the first 1,000
    # reviews the lead exceeds one draw but is below half a lot. Before
    # each drop in measured lots the remainder is below one draw. After
    # it, the remainder is at least a lot minus one draw. Adding the lead
    # thus changes agreement to disagreement at least every four draws.
    holding = rng.randint(2, 9)
    premium = rng.randint(1, 4)
    fee = rng.randint(15, 75)
    mismatch = (fee, 0, -holding - premium, 0, 0, 0, 0, 0, 0, 0)
    agreement = (0, 0, -holding, 0, 0, 0, 0, 0, 0, 0)
    return n, measured, "!=", planned, mismatch, agreement


def direct(n, left, rel, right, yes, no):
    """Charge the measured shortage at the appropriate rate each cycle."""
    assert rel == "!="
    a, stock, lot = left
    p, projected, unit = right
    fee, flagged_rate = yes[0], -yes[2]
    usual_rate = -no[2]
    cents = 0
    for x in range(n):
        balance = (stock + a*x) // lot
        reference = (projected + p*x) // unit
        if balance != reference:
            cents += fee - flagged_rate*balance
        else:
            cents -= usual_rate*balance
    return cents
