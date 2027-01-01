"""How do upgrades, cancellations and variable trial conversions affect a gym's monthly membership revenue?"""


def initial(seed):
    return (seed + 1, 80 + seed % 50, 200 + seed // 50 % 200,
            30 + seed // 10000 % 90, 0, 0)


def step(pulse, trials, basic, premium, cancellations, revenue):
    pulse = pulse * 69621 % 2147483647
    converted = trials * (20 + pulse // 71 % 17) // 100
    upgrades = basic // 16
    downgrades = premium // 23
    lost_basic = basic // 24
    lost_premium = premium // 37

    basic = basic + converted + downgrades - upgrades - lost_basic
    premium = premium + upgrades - downgrades - lost_premium
    cancellations += lost_basic + lost_premium
    revenue += basic * 29 + premium * 49
    trials = 80 + pulse % 71
    return (pulse, trials, basic, premium, cancellations, revenue)


def control(state, ticks):
    pulse, trials, basic, premium, cancellations, revenue = state
    joined = 0
    starting = basic + premium
    for _ in range(ticks):
        pulse = pulse * 69621 % 2147483647
        new = (20 + pulse // 71 % 17) * trials // 100
        joined += new
        flow = basic // 16 - premium // 23
        basic += new - flow - basic // 24
        premium += flow - premium // 37
        revenue += 29 * basic + 49 * premium
        trials = 80 + pulse % 71
    cancellations += starting + joined - basic - premium
    return (pulse, trials, basic, premium, cancellations, revenue)
