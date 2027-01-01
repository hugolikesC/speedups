"""Per-item prices with rates that are only valid on part of a billing run."""


def display_rent(days, opening, increment):
    return sum(opening + day * increment for day in range(days))


def tickets(count, quota, early, regular):
    return sum(early if seat < quota else regular for seat in range(count))


def shared_rent(days, handover, outgoing, incoming, daily=1200):
    # A group absent for the entire booking may have zero members.
    return sum(
        daily // outgoing if day < handover else daily // incoming
        for day in range(days)
    )


def departing_team(days, members, daily, standby):
    # One member leaves each evening. An empty room has a standby fee.
    return sum(
        daily // (members - day) if day < members else standby
        for day in range(days)
    )


def storage(days, free_days, tier_days, rate):
    # After the grace period the daily price rises by one rate per tier.
    return sum(
        0 if day < free_days else rate * (1 + (day - free_days) // tier_days)
        for day in range(days)
    )


def day_passes(days, closed, prices):
    # A closed day need not have a numeric price in the supplied price list.
    return sum(0 if day == closed else int(prices[day]) for day in range(days))


def vouchers(count, reserved, stack, group_size):
    # Redeem the last voucher first. Only the remaining guests split a fee.
    return sum(
        int(stack.pop()) if guest < reserved else 600 // group_size
        for guest in range(count)
    )


def cases():
    yield display_rent, (0, 150, 2), {}
    yield display_rent, (179, 450, -2), {}
    yield tickets, (250, 57, 80, 95), {}
    yield tickets, (4, 4, 80, None), {}
    yield tickets, (5, 4, 80, None), {}

    # Move the handover just inside or outside the booking.
    yield shared_rent, (0, 0, 0, 0), {}
    yield shared_rent, (11, 0, 0, 5), {}
    yield shared_rent, (11, 1, 0, 5), {}
    yield shared_rent, (11, 11, 3, 0), {"daily": 950}
    yield shared_rent, (11, 10, 3, 0), {"daily": 950}
    yield shared_rent, (11, 6, 3, 5), {}
    yield departing_team, (9, 0, 900, 25), {}
    yield departing_team, (12, 7, 900, 25), {}
    yield storage, (7, 7, 0, 25), {}
    yield storage, (8, 7, 0, 25), {}
    yield storage, (69, 7, 3, 25), {}

    yield day_passes, (3, 1, ["120", "closed", "140"]), {}
    yield day_passes, (3, 2, ["120", "closed", "140"]), {}
    yield day_passes, (3, 2, ["120", "150"]), {}
    yield day_passes, (3, 0, ["120", "150"]), {}

    # A failure after a redemption must leave the unused stack intact.
    yield vouchers, (3, 0, ["unused"], 3), {}
    yield vouchers, (2, 2, ["unused", "80", "75"], 0), {}
    yield vouchers, (3, 2, ["unused", "80", "75"], 0), {}
    yield vouchers, (3, 2, ["unused", "expired", "75"], 0), {}
    yield vouchers, (3, 2, ["75"], 1), {}
    yield vouchers, (5, 2, ["60", "75"], 3), {}
