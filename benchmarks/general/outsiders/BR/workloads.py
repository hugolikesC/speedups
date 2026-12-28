"""Rolling reports of the largest individual print run booked at a shop."""

from random import Random


def label():
    return ("Largest print runs over 28-day and 30-day planning periods",
            "Daily to fortnightly print runs across a 13-week archive")


def cases(seed):
    rand = Random(seed).random

    def draw(limit):
        return int(rand() * limit)

    def copies():
        # Proofs and small orders, common quantities, and bulk campaigns.
        category = draw(20)
        if category < 9:
            return 1 + draw(25)
        if category < 19:
            return (50, 100, 200, 250, 500, 1000)[draw(6)]
        return 1250 + 250 * draw(36)

    orders = []
    days = [0]
    for day in range(13 * 7):
        weekday = day % 7
        if weekday < 5:
            count = 18 + draw(23)
        elif weekday == 5:
            count = 4 + draw(9)
        else:
            count = 0
        orders.extend(copies() for _ in range(count))
        days.append(len(orders))

    # The monthly planning view uses the last six weeks of the same ledger.
    start = days[-43]
    recent = tuple(offset - start for offset in days[-43:])
    return {
        "ordinary": ("peak", tuple(orders[start:]), recent, (28, 30)),
        "adverse": ("peak", tuple(orders), tuple(days), (1, 3, 7, 14)),
    }


def _roll(daily, width):
    if width == 1:
        return daily
    best = max(daily[:width])
    answers = [best]
    for end in range(width, len(daily)):
        incoming = daily[end]
        if incoming >= best:
            best = incoming
        elif daily[end - width] == best:
            best = max(daily[end - width + 1:end + 1])
        answers.append(best)
    return tuple(answers)


def special(payload):
    """Collapse each day once and repair a rolling maximum only on expiry."""
    kind, orders, cuts, widths = payload
    if kind != "peak":
        raise ValueError(kind)
    daily = tuple(max(orders[a:b]) if a < b else 0 for a, b in zip(cuts, cuts[1:]))
    return tuple(_roll(daily, width) for width in widths)
