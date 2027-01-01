"""What timber volume can a managed stand yield under periodic dry years and a fixed thinning policy?"""


def solve(seed, n):
    capacity = 4000 + seed % 3000
    reserve = capacity * 3 // 5
    trigger = capacity * 3 // 4
    volume = capacity // 2
    phase = seed // 3000 % 13
    harvest = 0
    cuts = 0
    for year in range(n):
        growth = volume * (capacity - volume) // (5 * capacity)
        volume += growth
        if (phase + year) % 13 == 0:
            volume -= volume // 12
        if volume >= trigger:
            harvest += volume - reserve
            volume = reserve
            cuts += 1
    return volume, harvest, cuts


def control(seed, n):
    capacity = 4000 + seed % 3000
    reserve = capacity * 3 // 5
    trigger = capacity * 3 // 4
    volume = capacity // 2
    phase = seed // 3000 % 13
    year = harvest = cuts = 0
    visits = {}
    # After each cut only the weather phase distinguishes two restarts.
    while year < n:
        volume += volume * (capacity - volume) // (5 * capacity)
        if not phase:
            volume -= volume // 12
        phase = (phase + 1) % 13
        year += 1
        if volume < trigger:
            continue
        harvest += volume - reserve
        cuts += 1
        volume = reserve
        if phase in visits:
            last, wood, count = visits[phase]
            copies, extra = divmod(n - year, year - last)
            harvest += copies * (harvest - wood)
            cuts += copies * (cuts - count)
            year = n - extra
        else:
            visits[phase] = year, harvest, cuts
    return volume, harvest, cuts
