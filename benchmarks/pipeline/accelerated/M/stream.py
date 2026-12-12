"""Two live reports from a temperature-controlled optical plate reader."""

from itertools import compress
from json.encoder import encode_basestring_ascii as quote
from operator import itemgetter, ne
from random import Random


class _Spectrum:
    """A complete spectrum of signed integer readings."""

    def __init__(self, names):
        indices = range(len(names))
        order = sorted(indices, key=names.__getitem__)
        self.reorder = None if order == list(indices) else itemgetter(*order)
        # Escape percent signs in the JSON labels before adding placeholders.
        fields = ("[" + quote(names[i]).replace("%", "%%") + ",%s]" for i in order)
        self.pattern = "[" + ",".join(fields) + "]\n"

    def encode(self, values):
        if self.reorder is not None:
            values = self.reorder(values)
        # On exact integers str(x) is already the JSON number token.
        return (self.pattern % values).encode("ascii")


class _Temperatures:
    """A slow multiplexed readout with independent channel status."""

    def __init__(self, names):
        order = sorted(range(len(names)), key=names.__getitem__)
        self.fields = [None] * len(names)
        for pos, src in enumerate(order):
            lead = "[[" if pos == 0 else "],["
            prefix = (lead + quote(names[src]) + ",").encode("ascii")
            self.fields[src] = src, pos, prefix
        self.parts = [b""] * len(names) + [b"]]\n"]
        self.previous = None

    def encode(self, values):
        old = self.previous
        if values == old:
            return self.reply
        fields = self.fields if old is None else compress(self.fields, map(ne, values, old))
        parts = self.parts
        for src, pos, prefix in fields:
            value = values[src]
            if type(value) is int:
                token = str(value).encode("ascii")
            elif value is None:
                token = b"null"
            else:
                token = quote(value).encode("ascii")
            parts[pos] = prefix + token
        self.reply = b"".join(parts)
        self.previous = values
        return self.reply


def _noise(rng, radius):
    return int(rng.random() * (2 * radius + 1)) - radius


def _spectra(rng):
    names = tuple(f"{nm} nm" for nm in range(400, 784, 2))
    offsets = [_noise(rng, 50) for _ in names]
    frames = []
    for scan in range(128):
        # Two broad peaks with opposite signs in a difference spectrum.
        gain = 11_000 - 38 * scan + _noise(rng, 60)
        loss = 6_500 + 15 * scan + _noise(rng, 40)
        high = 54 + scan // 32
        low = 116 - scan // 40
        frames.append(tuple(
            offset + gain * 81 // (81 + (i - high) ** 2)
            - loss * 144 // (144 + (i - low) ** 2) + _noise(rng, 35)
            for i, offset in enumerate(offsets)
        ))
    return names, frames, _Spectrum


def _plate(rng):
    # Acquisition scans columns. The display groups wells by lettered row.
    names = tuple(f"{row}{col:02d} · 0.01 °C" for col in range(1, 13) for row in "ABCDEFGH")
    targets = [400 * (i // 8 - 3) + _noise(rng, 5) for i in range(96)]
    loose = int(rng.random() * 96)
    readings = [None] * 96
    frames = []
    packet = 0
    for poll in range(150):
        if poll % 5 != 4:
            sweep, column = divmod(packet, 12)
            packet += 1
            for i in range(8 * column, 8 * column + 8):
                if sweep == 0:
                    readings[i] = "Warming up"
                elif i == loose and 3 <= sweep < 6:
                    readings[i] = "Open probe"
                elif rng.random() < 0.006:
                    readings[i] = None
                elif rng.random() < 0.006:
                    readings[i] = "ADC checksum error"
                elif type(readings[i]) is not int or rng.random() < 0.45:
                    readings[i] = targets[i] + _noise(rng, 2)
        frames.append(tuple(readings))
    return names, frames, _Temperatures


def cases(seed: int):
    rng = Random(seed)
    return {"difference-spectrum": _spectra(rng), "plate-temperature": _plate(rng)}
