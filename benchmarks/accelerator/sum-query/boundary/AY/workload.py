"""Extra crew time for a change of stair tread depth at a saw bench."""

SOURCE = "sum(bench[3] * (bench[1] + ticket[1] * (ticket[2] + bench[2]) + ticket[3]) for ticket in tickets for bench in benches if bench[0] != ticket[0])"


def direct(data):
    tickets = data["tickets"]
    benches = data["benches"]
    return sum(bench[3] * (bench[1] + ticket[1] * (ticket[2] + bench[2]) + ticket[3]) for ticket in tickets for bench in benches if bench[0] != ticket[0])


def generate(seed, n):
    state = seed % 2147483646 + 1

    def draw(span):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % span

    tickets = []
    benches = []
    for index in range(n):
        # The shop releases one special-depth order per five tickets.
        target = (260, 300, 300, 320)[draw(4)] if index % 5 == 1 else 280
        tickets.append((target, 1 + draw(3), 6 + draw(13), 12 + draw(31)))

        # Most idle benches still have the standard depth setting.
        setting = (280, 280, 280, 280, 280, 280, 300, 300, 260, 320)[draw(10)]
        benches.append((setting, 25 + draw(66), 4 + draw(9), 1 + draw(2)))
    return {"tickets": tuple(tickets), "benches": tuple(benches)}
