"""Quarter-second idle lighting updates for a fleet of ticket kiosks."""


def generate(seed, n, m, horizon):
    word = (1 << 64) - 1
    state = (seed + 1) & word

    def draw(bound):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & word
        return (state * bound) >> 64

    nxt = []
    cost = []
    profiles = []
    while len(nxt) < n:
        base = len(nxt)
        free = n - base
        # Complete rectangular tables. A short remainder can represent a
        # simple indicator without independently adjustable screen levels.
        levels = min(12 + draw(25), max(1, free // 8))
        period = min(8 + draw(25), free // levels)
        idle = (levels - 1) * (20 + draw(30)) // 100
        increment = (2000 + draw(3001)) // max(1, levels - 1)
        peak = 120 + draw(281)
        allowance = peak * (25 + draw(21)) // 100
        budget = idle * increment + allowance
        fade = 1 + draw(3)
        profiles.append((base, levels, period, idle))

        # The illuminated rim breathes. Its bright phases reduce the
        # requested screen setting. The driver can only fade so quickly.
        half = max(1, period // 2)
        for phase in range(period):
            ramp = min(phase, period - phase)
            rim = peak * ramp * ramp // (half * half)
            excess = max(0, rim - allowance)
            target = max(0, idle - (excess + increment // 2) // increment)
            following = base + ((phase + 1) % period) * levels
            for level in range(levels):
                change = min(fade, max(-fade, target - level))
                nxt.append(following + level + change)
                cost.append(level * increment + rim - budget)

    queries = []
    lower = horizon // 2
    for i in range(m):
        base, levels, period, idle = profiles[draw(len(profiles))]
        mode = draw(10)
        if mode < 5:
            # A transaction just finished with a bright screen.
            phase = 0
            level = levels - 1 - draw((levels + 2) // 3)
        elif mode < 8:
            # Inspect a kiosk that was already idle.
            phase = draw(period)
            level = max(0, idle - draw(3))
        else:
            # Replay any saved setting after an interruption.
            phase = draw(period)
            level = draw(levels)
        start = base + phase * levels + level
        ticks = horizon if i == 0 else lower + draw(horizon - lower + 1)
        queries.append((start, ticks))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    result = []
    for state, ticks in queries:
        energy = 0
        for _ in range(ticks):
            energy += cost[state]
            state = nxt[state]
        result.append((state, energy))
    return tuple(result)
