"""Rolling five-minute observations from a synthetic weather mast."""
from random import Random


def _observation(tick, front, has_wind, backup, rng):
    # A cool, wet front crosses the mast during the daytime warming trend.
    rise = min(tick, 100)
    temp = -20 + rise - (tick - rise) // 2 - front + rng.randrange(-2, 3)
    humidity = min(100, 83 - rise // 4 + front + rng.randrange(-3, 4))
    pressure = 101500 - 23 * front + rng.randrange(-10, 11)
    speed = 18 + 2 * front + rng.randrange(-7, 8)
    gust = speed + rng.randrange(4, 29)
    bearing = (305 + tick // 2 + front + rng.randrange(-6, 7)) % 360
    rain = max(0, (front - 15 + rng.randrange(-3, 4)) // 3)

    sample = {
        "air (0.1 °C)": temp,
        "humidity (%)": humidity,
        "pressure (Pa)": pressure,
        "wind_online": has_wind,
    }
    wind = {
        "wind (0.1 m/s)": speed,
        "gust (0.1 m/s)": gust,
        "from (°)": bearing,
        "gusty": gust >= 80,
    } if has_wind else {}
    gauge = {
        "rain (0.1 mm)": None if backup else rain,
        "wet": int(rain > 0) if backup else rain > 0,
    }
    # The gateway appends these packets in arrival order.
    if rng.randrange(5) == 0:
        sample.update(gauge)
        sample.update(wind)
    else:
        sample.update(wind)
        sample.update(gauge)
    return sample


def _report(recent, minute, oldest_first=False):
    amounts = [sample["rain (0.1 mm)"] for sample in recent]
    complete = len(amounts) == 12 and None not in amounts
    record = {
        "exposure": "Open ridge — north",
        "elapsed_min": minute,
        "samples": len(recent),
        "hour_rain (0.1 mm)": sum(amounts) if complete else None,
    }
    if not recent[0]["wind_online"]:
        record["note"] = "No wind packet"
    elif amounts[0] is None:
        record["note"] = 'Gauge offline — using "wet" contact'

    ages = range(len(recent))
    for age in (reversed(ages) if oldest_first else ages):
        prefix = f"{5 * age}m/"
        for key, value in recent[age].items():
            record[prefix + key] = value
    return record


def cases(seed: int) -> dict[str, list[dict]]:
    rng = Random(seed)
    peak = rng.randrange(60, 82)
    outage = peak - rng.randrange(12, 18)
    restored = outage + rng.randrange(3, 6)
    recent, frames = [], []
    for tick in range(144):
        front = max(0, 30 - abs(tick - peak))
        has_wind = not (outage <= tick < restored)
        backup = peak + 9 <= tick < peak + 18
        sample = _observation(tick, front, has_wind, backup, rng)
        recent.insert(0, sample)
        del recent[12:]
        frames.append(_report(recent, 5 * tick))
        if tick == restored:
            # On reconnection the archive also publishes its chronological view.
            frames.append(_report(recent, 5 * tick, oldest_first=True))
    return {"weather-window": frames}
