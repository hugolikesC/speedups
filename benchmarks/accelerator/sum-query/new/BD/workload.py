"""Count individual placement options on a shared office day."""


SOURCE = "sum(bank[3] * (bank[2] - team[1] + 1) * window[3] * (window[1] - team[2] + 1) for team in teams for bank in banks if team[1] < bank[2] for window in windows if window[1] >= team[2])"


def direct(data):
    teams = data["teams"]
    banks = data["banks"]
    windows = data["windows"]
    return sum(bank[3] * (bank[2] - team[1] + 1) * window[3] * (window[1] - team[2] + 1) for team in teams for bank in banks if team[1] < bank[2] for window in windows if window[1] >= team[2])


def generate(seed, n):
    """Build n team requests and two inventories for a common site."""
    if not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 requests")
    state = seed & 0xFFFFFFFFFFFFFFFF

    def pick(options):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        return options[(state >> 32) % len(options)]

    # Request number, headcount, meeting duration in quarters, department.
    # Short huddles share the inventory with longer planning workshops.
    teams = []
    for number in range(n):
        if number % 4 == 0:
            people = pick((2, 3))
            duration = 2
        else:
            people = pick((3, 4, 4, 5, 6, 6, 8, 10, 12, 14))
            duration = pick((2, 3, 4, 4, 6, 8)) + people // 8
        teams.append((number, people, duration, pick(range(24))))

    # Bank number, floor, desks per row, number of identical free rows.
    banks = []
    for number in range((n + 7) // 8):
        width = pick((4, 6, 6, 8, 8, 10, 12, 16))
        banks.append((number, pick(range(1, 7)), width, pick((1, 1, 2, 3, 4))))

    # Each room belongs to exactly one group with one advertised interval.
    # Group number, duration, first quarter after opening, room count.
    windows = []
    for number in range((n + 5) // 6):
        length = pick((2, 3, 4, 4, 5, 6, 8, 10, 12))
        start = pick(range(41 - length))
        windows.append((number, length, start, pick((1, 1, 1, 2, 3))))
    return {"teams": tuple(teams), "banks": tuple(banks), "windows": tuple(windows)}
