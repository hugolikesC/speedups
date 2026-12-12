"""Validate ordered weather reports, rolling history and exact scalar types."""
from hashlib import sha256
import json

from records import cases


def _typed(record):
    return tuple((key, type(value), value) for key, value in record.items())


def _wire(record):
    assert type(record) is dict and 1 <= len(record) <= 400
    for key, value in record.items():
        assert type(key) is str and len(key) <= 4096
        if type(value) is str:
            assert len(value) <= 4096
        elif type(value) is int:
            assert -(2**63) <= value < 2**63
        else:
            assert value is None or type(value) is bool
    text = json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    wire = text.encode("utf-8")
    assert wire.endswith(b"}") and "°".encode("utf-8") in wire
    assert _typed(json.loads(wire)) == _typed(record)
    return wire


def _sample(sample):
    base = ("air (0.1 °C)", "humidity (%)", "pressure (Pa)", "wind_online")
    gauge = ("rain (0.1 mm)", "wet")
    wind = ("wind (0.1 m/s)", "gust (0.1 m/s)", "from (°)", "gusty")
    assert all(type(sample[k]) is int for k in base[:3])
    assert 0 <= sample["humidity (%)"] <= 100
    assert type(sample["wind_online"]) is bool
    if sample["wind_online"]:
        assert tuple(sample) in (base + wind + gauge, base + gauge + wind)
        assert all(type(sample[k]) is int for k in wind[:3])
        assert 0 <= sample[wind[0]] <= sample[wind[1]] and 0 <= sample[wind[2]] < 360
        assert sample["gusty"] is (sample[wind[1]] >= 80)
    else:
        assert tuple(sample) == base + gauge
    rain, wet = sample[gauge[0]], sample["wet"]
    if rain is None:
        assert type(wet) is int and wet in (0, 1)
    else:
        assert type(rain) is int and rain >= 0 and wet is (rain > 0)


def _check(seed):
    batch = cases(seed)
    assert type(batch) is dict and list(batch) == ["weather-window"]
    frames = batch["weather-window"]
    assert type(frames) is list and 60 <= len(frames) <= 250
    assert len(set(map(id, frames))) == len(frames)
    fields = sum(map(len, frames))
    assert 1500 <= fields <= 40000
    encoded = [_wire(frame) for frame in frames]
    size = sum(map(len, encoded))
    assert size < 4 * 1024**2

    history = []
    header = ("exposure", "elapsed_min", "samples", "hour_rain (0.1 mm)")
    overlap = changes = transitions = rekeys = reorders = replays = 0
    for i, record in enumerate(frames):
        newest = {k[3:]: v for k, v in record.items() if k.startswith("0m/")}
        _sample(newest)
        minute = record["elapsed_min"]
        assert type(minute) is int
        replay = i > 0 and minute == frames[i - 1]["elapsed_min"]
        if replay:
            replays += 1
            assert history[-2]["wind_online"] is False and newest["wind_online"] is True
            assert set(_typed(record)) == set(_typed(frames[i - 1]))
            assert encoded[i] != encoded[i - 1]
        else:
            assert minute == 5 * len(history)
            history.append(newest)

        window = history[-12:][::-1]
        assert type(record["samples"]) is int and record["samples"] == len(window)
        rain = [row["rain (0.1 mm)"] for row in window]
        total = record["hour_rain (0.1 mm)"]
        if len(rain) == 12 and None not in rain:
            assert type(total) is int and total == sum(rain)
        else:
            assert total is None

        note = not newest["wind_online"] or rain[0] is None
        keys = header + (("note",) if note else ())
        assert tuple(record)[:len(keys)] == keys
        if note:
            assert type(record["note"]) is str
        # Derive the whole ordered suffix from previously observed live samples.
        ages = list(enumerate(window))
        if replay:
            ages.reverse()
        expected = tuple((f"{5 * age}m/{key}", type(v), v)
                         for age, row in ages for key, v in row.items())
        assert _typed(record)[len(keys):] == expected

        if i:
            old = frames[i - 1]
            if old.keys() != record.keys():
                rekeys += 1
            elif tuple(old) != tuple(record):
                reorders += 1
            for key in old.keys() & record.keys():
                a, b = old[key], record[key]
                overlap += 1
                changes += type(a) is not type(b) or a != b
                if type(a) is not type(b) and a == b:
                    assert key.endswith("/wet") and {type(a), type(b)} == {bool, int}
                    transitions += 1
    assert len(history) == 144 and replays == 1 and rekeys and reorders and transitions

    fresh = cases(seed)["weather-window"]
    frames[0].clear()
    assert [_wire(row) for row in fresh] == encoded
    assert [_wire(row) for row in frames[1:]] == encoded[1:]
    print(f"seed {seed} | {len(frames)} records | {fields} fields | {size} UTF-8 bytes")
    print(f"  {changes}/{overlap} common fields changed | {transitions} equal but type changed")
    print(f"  {rekeys} key-set changes | {reorders} order changes with the same keys")
    print(f"  SHA256 {sha256(b''.join(encoded)).hexdigest()}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for example in (1, 2):
        _check(example)
    print("OK")
