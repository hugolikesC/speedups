"""Rental charges in cents for greenhouse bench layouts over a billing window."""

SOURCE = "sum(lease[2] * bank[2] * item[1] * day[1] * (item[2] - day[2] * item[3]) for lease in leases for bank in layouts if bank[0] == lease[0] for item in components if item[0] == bank[1] for day in calendar if day[0] < lease[1])"


def direct(data):
    leases = data["leases"]
    layouts = data["layouts"]
    components = data["components"]
    calendar = data["calendar"]
    return sum(lease[2] * bank[2] * item[1] * day[1] * (item[2] - day[2] * item[3])
               for lease in leases
               for bank in layouts if bank[0] == lease[0]
               for item in components if item[0] == bank[1]
               for day in calendar if day[0] < lease[1])


def generate(seed, n):
    """Make a rental book, bench configurations, price lines and billing days."""
    if not 1 <= n <= 8192:
        raise ValueError("expected one to 8192 rows per table")
    state = seed & 4294967295

    def draw(limit):
        nonlocal state
        state = (22695477 * state + 1) & 4294967295
        return (state * limit) >> 32

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    plans = max(1, n // 3)
    kits = max(1, n // 4)
    leases = []
    layouts = []
    components = []
    calendar = []
    first_weekday = draw(7)
    for i in range(n):
        # Frame, supports and accessories have separate daily price lines.
        line, kit = divmod(i, kits)
        if line == 0:
            units, daily = 1, 85 + draw(201)
        elif line == 1:
            units, daily = 2, 15 + draw(31)
        else:
            units, daily = 1 + draw(4), 4 + draw(16)
        components.append((kit, units, daily, draw(daily // 3 + 1)))

        # All configurations have a customer. Standard layouts attract
        # more repeat orders, and many banks use the same bench kit.
        plan = i if i < plans else draw(max(1, plans // 8) if draw(3) == 0 else plans)
        duration = (28, 28, 90, 365, n)[draw(5)]
        leases.append((plan, 1 + draw(min(n, duration)), 1 + draw(6), i))
        model = i if i < kits else draw(kits)
        layouts.append((i % plans, model, 1 + draw(9), i // plans))

        weekday = (first_weekday + i) % 7
        billable = int(i == 0 or draw(43) != 0)
        calendar.append((i, billable, int(weekday >= 5), weekday))

    return {"leases": shuffled(leases), "layouts": shuffled(layouts),
            "components": shuffled(components), "calendar": tuple(calendar)}
