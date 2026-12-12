"""High-frequency refrigeration telemetry with one-byte readings."""
from json.encoder import encode_basestring_ascii
from random import Random


class _Packet:
    """Prepare all JSON syntax and locate the one varying byte of each field."""

    def __init__(self, names, text):
        ordered = tuple(sorted(names))
        labels = tuple(map(encode_basestring_ascii, ordered))
        token = '"I"' if text else "0"
        between = "," + token + "],["
        wire = "[[" + between.join(labels) + "," + token + "]]\n"
        self.buffer = bytearray(wire, "ascii")

        # Skip the opening brackets, comma and any opening value quote.
        offset = 4 if text else 3
        if names == ordered and len(set(map(len, labels))) == 1:
            width = len(labels[0])
            self.slots = slice(offset + width, None, width + len(between))
        else:
            # Irregular labels still use the same packet, in original input order.
            positions = {}
            for name, label in zip(ordered, labels):
                offset += len(label)
                positions[name] = offset
                offset += len(between)
            self.offsets = tuple(positions[name] for name in names)
            self.slots = None

    def _fill(self, readings):
        target = self.buffer
        if self.slots is not None:
            target[self.slots] = readings
        else:
            for i, value in zip(self.offsets, readings):
                target[i] = value
        return bytes(target)


class _Pulses(_Packet):
    def __init__(self, names):
        super().__init__(names, False)
        self.digits = bytes.maketrans(bytes(range(10)), b"0123456789")

    def encode(self, values):
        return self._fill(bytes(values).translate(self.digits))


class _Modes(_Packet):
    def __init__(self, names):
        super().__init__(names, True)
        self.previous = None

    def encode(self, values):
        if values != self.previous:
            self.reply = self._fill("".join(values).encode("ascii"))
            self.previous = values
        return self.reply


def _fan_windows(seed):
    """Twelve sections, eight tachometers each, sampled every 100 ms."""
    rng = Random(seed)
    names = tuple(f"section/{s:02d}/fan/{f:02d}"
                  for s in range(1, 13) for f in range(1, 9))
    speed = [rng.randrange(850, 2601) for _ in range(12)]
    offset = [rng.randrange(-38, 39) for _ in names]
    phase = [rng.randrange(300) for _ in names]
    frames = []
    for tick in range(192):
        if tick and tick % 10 == 0:
            for s, rpm in enumerate(speed):
                speed[s] = max(750, min(2650, rpm + rng.randrange(-90, 91)))
        counts = []
        for i, bias in enumerate(offset):
            rpm = speed[i // 8] + bias + rng.randrange(-8, 9)
            # Two pulses per revolution yield rpm / 300 pulses per window.
            # Carry the fractional phase across window boundaries.
            pulses, phase[i] = divmod(phase[i] + rpm, 300)
            counts.append(pulses)
        frames.append(tuple(counts))
    return names, frames, _Pulses


def _zone_modes(seed):
    """Twelve racks, twelve zones each, reporting twice a second."""
    rng = Random(seed)
    names = tuple(f"rack/{r:02d}/zone/{z:02d}"
                  for r in range(1, 13) for z in range(1, 13))
    scans = [[] for _ in range(180)]
    for _ in names:
        # Draw durations in half-second ticks and stagger the controller phases.
        cooling = rng.randrange(180, 361)
        period = cooling + rng.randrange(90, 241)
        normal_end = 48 * period
        defrost_end = normal_end + rng.randrange(480, 901)
        drain_end = defrost_end + rng.randrange(60, 121)
        cycle = drain_end + rng.randrange(30, 61)
        start = rng.randrange(cycle)
        for tick, scan in enumerate(scans):
            t = (start + tick) % cycle
            if t < normal_end:
                code = "C" if t % period < cooling else "I"
            elif t < defrost_end:
                code = "D"
            elif t < drain_end:
                code = "R"
            else:
                code = "F"
            scan.append(code)
    return names, list(map(tuple, scans)), _Modes


def cases(seed: int) -> dict[str, tuple]:
    return {"fan-pulses": _fan_windows(seed), "zone-modes": _zone_modes(seed)}
