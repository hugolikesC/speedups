"""Ticket budget variance for banks of linked arcade prize relays."""


def generate(seed, n, m, horizon):
    """Build fixed relay cues and audits spanning different numbers of hits."""
    state = seed

    def pick(count):
        # One fixed-width draw regardless of the size of the choice set.
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & ((1 << 64) - 1)
        return (state * count) >> 64

    nxt, cost, banks = [], [], []
    while len(nxt) < n:
        base = len(nxt)
        room = n - base
        cabinets = min(room, 2 + pick(9))
        waves = min(room // cabinets, 2 + pick(9))
        regular = cabinets * waves
        spare = room - regular
        welcome = min(spare, pick(cabinets + 4))
        if spare - welcome == 1:
            welcome += 1
        banks.append((base, regular, welcome))

        # Cue numbers group each cabinet's waves together. The light
        # visits every cabinet once before moving to the next prize tier.
        lead = pick(cabinets)
        direction = 1 if pick(2) else -1
        jackpot = 25 + 5 * pick(17)
        for cabinet in range(cabinets):
            following = (cabinet + direction) % cabinets
            target = base + following * waves
            award = 2 + pick(6)
            for wave in range(waves):
                final = following == lead and wave == waves - 1
                tier = (wave + 1) % waves if following == lead else wave
                nxt.append(target + tier)
                tickets = award + wave + (jackpot if final else 0)
                cost.append(tickets - 10)

        # Optional entrance cues feed a common countdown and a welcome
        # award. Regular play never returns to these one-time cues.
        entry = base + regular
        for offset in range(welcome):
            if offset == 0:
                nxt.append(base + lead * waves)
                cost.append(20 + 5 * pick(3) - 10)
            elif offset <= 2:
                nxt.append(entry + offset - 1)
                cost.append(15 - 5 * offset - 10)
            else:
                nxt.append(entry + pick(3))
                cost.append(2 + pick(6) - 10)

    queries = []
    low = horizon // 2
    for i in range(m):
        base, regular, welcome = banks[pick(len(banks))]
        if welcome and pick(5) == 0:
            start = base + regular + pick(welcome)
        else:
            start = base + pick(regular)
        hits = horizon if i == 0 else low + pick(horizon - low + 1)
        queries.append((start, hits))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for cue, hits in queries:
        variance = 0
        for _ in range(hits):
            variance += cost[cue]
            cue = nxt[cue]
        append((cue, variance))
    return tuple(answers)
