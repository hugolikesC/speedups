"""Synthetic environmental status boards and rotating-equipment telemetry."""
from math import isqrt
from random import Random


_ZONES = ("West wing", "Atrium", "Café", "Archives", 'Exhibit "B"',
          "Plant room", "Studio α", "East wing")
_POINTS = ("motor-in", "motor-out", "fan-in", "fan-out")
# One 100 Hz cycle at 2 kHz, in hundredths of full scale. Ten cycles per packet.
_WAVE = (0, 31, 59, 81, 95, 100, 95, 81, 59, 31,
         0, -31, -59, -81, -95, -100, -95, -81, -59, -31) * 10


def _status(rng):
    frames = []
    # Each probe sends on its own minute of a 15-minute reporting cycle.
    latest = []
    for i in range(96):
        minute = 480 - (480 - i) % 15
        latest.append((minute, rng.randint(188, 243), rng.randint(37, 64),
                       rng.randint(2800, 3160), rng.randint(-86, -45)))

    for tick in range(32):
        minute = 480 + tick // 2
        outage = 9 <= tick <= 12
        table, values = {}, {}
        if outage:
            values[0] = {"link": "down", "since_second": 480 * 60 + 9 * 30}
        for i, packet in enumerate(latest):
            zone, offset = divmod(i, 12)
            name = f"{_ZONES[zone]}/probe-{offset + 1:02d}"
            if outage and zone == 2:
                # Transmissions lost during the gateway restart are not replayed.
                table[name] = 0
                continue
            sampled, temp, rh, battery, signal = packet
            if tick and tick % 2 == 0 and minute % 15 == i % 15:
                sampled = minute
                temp += rng.randint(-3, 3)
                rh += rng.randint(-2, 2)
                battery += rng.randint(-2, 1)
                signal += rng.randint(-3, 3)
                latest[i] = sampled, temp, rh, battery, signal
            version = 1 + 96 * sampled + i
            table[name] = version
            values[version] = {
                "link": "up", "sample_minute": sampled,
                "reading": {"temperature_dC": temp, "humidity_pct": rh},
                "battery_mV": battery, "rssi_dBm": signal,
            }
        frames.append((table, values))
    return frames


def _axis(rng, amplitude):
    """Integer RMS and absolute peak of 200 noisy acceleration samples."""
    energy = peak = 0
    for level, noise in zip(_WAVE, rng.randbytes(200)):
        raw = (amplitude * level + 50) // 100 + (noise & 15) - (noise >> 4)
        energy += raw * raw
        peak = max(peak, abs(raw))
    return isqrt(energy // 200), peak


def _vibration(rng):
    frames = []
    load = [rng.randint(45, 130) for _ in range(16)]
    gains = [(rng.randint(70, 95), rng.randint(90, 120), rng.randint(35, 65))
             for _ in range(64)]
    temperatures = [rng.randint(3550, 5750) for _ in range(64)]
    latest = {}
    gateways = list(range(16))
    for tick in range(24):
        table, values = {}, {}
        rng.shuffle(gateways)  # Arrival order varies between acquisition windows.
        for fan in gateways:
            load[fan] += rng.randint(-1, 1)
            # One missed heartbeat holds the last sample. Two hide the unit.
            # Its first heartbeat back precedes the next complete measurement.
            if fan == 5 and tick in (9, 10):
                continue
            for location, label in enumerate(_POINTS):
                i = fan * 4 + location
                if tick and tick % 10 == 0:
                    temperatures[i] += rng.randint(-4, 4)
                if fan != 5 or tick not in (8, 11):
                    axes = tuple(_axis(rng, load[fan] * gain // 100) for gain in gains[i])
                    latest[i] = tick, temperatures[i], axes
                measured, temperature, axes = latest[i]
                version = 64 * measured + i
                name = f"line-{fan // 4 + 1}/fan-{fan % 4 + 1}/{label}"
                table[name] = version
                values[version] = {
                    "end_ms": (measured + 1) * 100, "samples_per_axis": 200,
                    "rms_mg": [rms for rms, peak in axes],
                    "peak_mg": [peak for rms, peak in axes],
                    "temperature_centi_c": temperature,
                }
        frames.append((table, values))
    return frames


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    rng = Random(seed)
    return {"r-sensor-status": _status(rng), "r-fan-vibration": _vibration(rng)}
