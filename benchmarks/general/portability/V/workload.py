"""Find the first quarter-hour report in each requested station and gust band."""

from random import Random


_STATIONS = 12
_BANDS = 6


def project(row):
    """Encode the station and the band of its highest five-minute gust."""
    peak = max(row[2], row[3], row[4])
    return row[1] * _BANDS + min(peak // 50, _BANDS - 1)


def special(rows, requests):
    """Build a fresh direct-address table for the regional reporting network."""
    first = [-1] * (_STATIONS * _BANDS)
    for index, (_, station, peak, second, third) in enumerate(rows):
        if second > peak:
            peak = second
        if third > peak:
            peak = third
        key = station * _BANDS + (peak // 50 if peak < 250 else 5)
        if first[key] == -1:
            first[key] = index
    return tuple(first[q] if 0 <= q < len(first) else -1 for q in requests)


def _day(rng, late):
    def draw(limit):
        return int(rng.random() * limit)

    # Five-minute periods. A shared daytime rise precedes a moving gust front.
    background = 32 + draw(9)
    wind = tuple(background + max(0, 75 - abs(t - 156) * 3 // 4) + draw(13) - 6
                 for t in range(288))
    arrival = (252 if late else 202) + draw(5)
    decline = 120 if late else 18
    strength = 188 + draw(25)
    exposure = (55,) + tuple(75 + draw(40) for _ in range(_STATIONS - 2)) + (115,)

    rows = []
    for start in range(0, 288, 3):
        for station, percent in enumerate(exposure):
            center = arrival + 2 * station
            gusts = []
            for t in range(start, start + 3):
                pulse = max(0, strength - decline * abs(t - center))
                gusts.append((wind[t] + pulse + draw(17) - 8) * percent // 100)
            rows.append((5 * start, station, *gusts))
    return tuple(rows)


def cases(seed):
    rng = Random(seed)
    overview = tuple(site * _BANDS + band for site in (0, 3, 7, 11)
                     for band in range(_BANDS))
    upper = tuple(site * _BANDS + band for band in (5, 4, 3)
                  for site in range(_STATIONS))
    return {
        "ordinary": (_day(rng, False), overview),
        "adverse": (_day(rng, True), upper),
    }
