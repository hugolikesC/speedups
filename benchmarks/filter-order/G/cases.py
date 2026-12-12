"""Fresh waveform, document and image batches for three-predicate filtering."""
from random import Random


def _active(frame):
    change = sum(abs(a - b) for a, b in zip(frame, frame[1:]))
    return change >= 8 * (len(frame) - 1)


def _unclipped(frame):
    return 0 not in frame and 255 not in frame


def _twenty_ms(frame):
    return len(frame) == 160


def _frames(rng):
    """Unsigned 8-bit samples at 8 kHz, with several capture durations."""
    frames = []
    for _ in range(896):
        length = rng.choice((80, 120, 160, 240, 320))
        period = rng.choice((8, 12, 16, 20, 24, 32, 48, 64, 80))
        amplitude = rng.randrange(2, 171)
        cycle = bytearray()
        for i in range(period):
            triangle = 4 * abs(i - period // 2) - period
            value = 128 + amplitude * triangle // period + rng.randrange(-2, 3)
            cycle.append(min(255, max(0, value)))
        phase = rng.randrange(period)
        samples = cycle * ((phase + length + period - 1) // period)
        frames.append(samples[phase:phase + length])
    return frames


_TERMS = tuple("""
air cable case channel charge check circuit clean coil connector contact control
cooling cover current cycle data device display door drain drive fan filter flow
frame fuse housing inlet inspect joint level light line log motor mount noise
normal output panel port power pressure pump reading record relay replace report
reset return seal sensor service signal speed supply switch terminal test time
valve vent voltage warning wear wire
""".split())

_STANDARD = tuple("""
inspect the battery enclosure and record temperature near each cable terminal
compare current readings with previous service log then verify sensor alignment
cooling fan operation contact resistance and final enclosure seal
""".split())


def _battery(note):
    return " battery " in note


def _temperature(note):
    return " temperature " in note


def _varied(note):
    return len(set(note.split())) >= 27


def _notes(rng):
    """Two ordered collections of lowercase, space-delimited service tags."""
    rows = []
    for main, other in (("temperature", "battery"), ("battery", "temperature")):
        pool = _TERMS * 3 + (main,) * 12 + (other,)
        standard = rng.randrange(1024)
        for i in range(1024):
            words = _STANDARD if i == standard else rng.choices(pool, k=rng.randrange(20, 65))
            # Padding makes a substring search an exact token match at both ends.
            rows.append(" " + " ".join(words) + " ")
    return rows


_WIDTH = 64
_AREA = _WIDTH * 24
_PAPER = bytes(208 + (x & 31) for x in range(256))
_INK = bytes(24 + (x & 31) for x in range(256))
_DARK = bytes([1]) * 112 + bytes(144)


def _brightness(tile):
    return 140 * _AREA <= sum(tile) <= 215 * _AREA


def _coverage(tile):
    dark = tile.translate(_DARK).count(1)
    return _AREA <= 8 * dark <= 3 * _AREA


def _edges(tile):
    for y in (6, 11, 16):
        line = tile[y * _WIDTH:(y + 1) * _WIDTH]
        if sum(abs(a - b) >= 96 for a, b in zip(line, line[1:])) < 12:
            return False
    return True


def _labels(rng):
    """Noisy 64 by 24 grayscale crops of printed vertical stripes."""
    rows = []
    for _ in range(320):
        noise = rng.randbytes(_AREA)
        tile = bytearray(noise.translate(_PAPER))
        ink = noise.translate(_INK)
        widths = [rng.randrange(2, 5) for _ in range(8)]
        top = rng.randrange(3, 6)
        left = rng.randrange(7, 10)
        drift = rng.randrange(-1, 2)
        for dy in range(16):
            base = (top + dy) * _WIDTH + left + drift * (dy // 8)
            for j, width in enumerate(widths):
                x = base + 6 * j
                tile[x:x + width] = ink[x:x + width]
        rows.append(bytes(tile))
    return rows


def cases(seed):
    """Return three fresh batches using only a local random generator."""
    rng = Random(seed)
    return [
        ("g-frames", (_active, _unclipped, _twenty_ms), _frames(rng)),
        ("g-notes", (_battery, _temperature, _varied), _notes(rng)),
        ("g-labels", (_brightness, _coverage, _edges), _labels(rng)),
    ]
