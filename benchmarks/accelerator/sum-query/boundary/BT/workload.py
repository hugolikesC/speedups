"""Total water circulated by a schedule of tiered fountain shows."""

SOURCE = "sum((show[1] - show[2]) * cue[2] * cue[3] * (tier[2] - tier[3]) * jet[1] * (jet[2] + jet[3]) for show in shows for cue in cues if cue[0] == show[0] for tier in tiers if tier[0] == cue[1] for jet in jets if jet[0] == tier[1])"


def direct(data):
    shows = data["shows"]
    cues = data["cues"]
    tiers = data["tiers"]
    jets = data["jets"]
    return sum((show[1] - show[2]) * cue[2] * cue[3] * (tier[2] - tier[3]) * jet[1] * (jet[2] + jet[3]) for show in shows for cue in cues if cue[0] == show[0] for tier in tiers if tier[0] == cue[1] for jet in jets if jet[0] == tier[1])


def generate(seed, n):
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    def codes(first, typical):
        # Cover each code twice when possible. Established designs have
        # lower numbers and are more likely to occur in additional rows.
        groups = (n + typical - 1) // typical
        rows = [first + i % groups for i in range(min(n, 2 * groups))]
        while len(rows) < n:
            rows.append(first + min(draw(groups), draw(groups)))
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return rows

    shows = []
    for number, program in enumerate(codes(100, 6)):
        scheduled = 1 + draw(8)
        cancelled = draw(min(3, scheduled)) if draw(5) == 0 else 0
        shows.append((program, scheduled, cancelled, number + 1))

    cues = tuple((program, channel, 1 + draw(18), 1 + draw(5))
                 for program, channel in zip(codes(100, 6), codes(10000, 4)))

    tiers = []
    for channel, layout in zip(codes(10000, 4), codes(20000, 3)):
        installed = 1 + draw(6)
        offline = draw(min(3, installed)) if draw(6) == 0 else 0
        tiers.append((channel, layout, installed, offline))

    flows = (50, 75, 100, 125, 150, 200)
    jets = tuple((layout, 1 + draw(12), flows[draw(len(flows))], draw(9) - 4)
                 for layout in codes(20000, 3))
    return {"shows": tuple(shows), "cues": cues, "tiers": tuple(tiers), "jets": jets}
