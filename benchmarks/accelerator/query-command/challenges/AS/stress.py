"""Exact margin adjustments when a report omits one sales channel."""


SOURCE = "sum(plan[1] * sale[1] * (sale[2] - sale[3]) * tier[1] for plan in scenarios for sale in sales if sale[0] != plan[0] for tier in tiers if tier[0] < sale[1])"


def cases():
    # At volume q the rate increments sum to q. The correction at q
    # itself is excluded. At volume one only the base rate of one applies.
    q = 524288
    tiers = ((1, q, 2, 1), (q, -q, 3, 1), (0, 1, 1, 1), (1, -1, 2, 2))
    omit = ((-9, 1, 11, 1),)
    unit_gain = (41, 1, 12, 11)
    unit_loss = (41, 1, 11, 12)

    # Reversing price and cost changes the sign of a q**3 adjustment.
    def gains(channel, count):
        return ((channel, q, 10000 + q, 10000),) * count

    def losses(channel, count):
        return ((channel, q, 10000, 10000 + q),) * count

    def case(label, sales, answer, plans=omit, rates=tiers):
        data = {"scenarios": plans, "sales": sales, "tiers": rates}
        return label, SOURCE, data, answer

    # Two smaller channels together carry exactly 64 full lots.
    positive = gains(0, 32) + gains(31, 32)
    negative = losses(0, 32) + losses(31, 32)
    edge = 1 << 63

    # The two views retain opposite large channels and one shared loss.
    paired = ((-9, 5, 12, 1), (0, 5, 12, 2))
    opposite = gains(-9, 80) + losses(0, 80) + (unit_loss,)

    # Two identical adjustments of half a million each apply to the
    # residual one-cent margin. The highest threshold is exactly tied.
    narrow = ((-9, 1000000, 1000000, 0),) * 160
    narrow += ((31, 1000000, 1000000, 999999),) * 96
    half = (0, 500000, 1, 1)
    rates = (half, (1000000, -1000000, 2, 1), half)

    return (
        # The full amount is 2**64 + 1. Dropping channel -9 leaves one.
        case("single unit retained", gains(-9, 128) + (unit_gain,), 1),
        # Full amount -1 minus the minimum signed integer.
        case("maximum after exclusion", losses(-9, 64) + positive + (unit_loss,), edge - 1),
        # Both operands fit a signed word. Their difference does not.
        case("one beyond maximum", losses(-9, 63) + positive, edge),
        case("minimum after exclusion", gains(-9, 63) + negative, -edge),
        case("one below minimum", gains(-9, 63) + negative + (unit_loss,), -edge - 1),
        case("opposing reports", opposite, -10, paired),
        case("one cent margin", narrow, 96 * 10**18, ((-9, 1000000, 13, 1),), rates),
        case("empty rate schedule", gains(-9, 72) + positive, 0, rates=()),
    )
