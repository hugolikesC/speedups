"""What will a depot pay for overnight charging and a steady hourly base load?"""


def solve(seed, n):
    start = seed % 168
    base = 3 + seed // 168 % 10
    charge = 12 + seed // 1680 % 37
    energy = 0
    bill = 0
    for i in range(n):
        slot = (start + i) % 168
        hour = slot % 24
        draw = base
        if hour < 6:
            draw += charge
            rate = 8
        elif slot < 120 and hour >= 16 and hour < 20:
            rate = 29
        else:
            rate = 14
        energy += draw
        bill += draw * rate
    return energy, bill


def control(seed, n):
    start = seed % 168
    base = 3 + seed // 168 % 10
    charge = 12 + seed // 1680 % 37

    def counts(t):
        days, hour = divmod(t, 24)
        weeks, day = divmod(days, 7)
        night = 6 * days + min(hour, 6)
        peak = weeks * 20 + min(day, 5) * 4
        if day < 5 and hour > 16:
            peak += min(hour - 16, 4)
        return night, peak

    night0, peak0 = counts(start)
    night1, peak1 = counts(start + n)
    cheap = night1 - night0
    units = n * base + cheap * charge
    cents = 14 * units - 6 * cheap * (base + charge) + 15 * base * (peak1 - peak0)
    return units, cents
