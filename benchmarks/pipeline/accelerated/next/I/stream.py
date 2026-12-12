"""Synthetic electricity reports with a fixed history window and tariff registers."""

from collections import deque
from itertools import accumulate
from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random


def _labels(names):
    indices = sorted(range(len(names)), key=names.__getitem__)
    reorder = None if indices == list(range(len(names))) else itemgetter(*indices)
    quoted = [encode_basestring_ascii(names[i]).encode("ascii") for i in indices]
    return quoted, reorder


class HistoryWriter:
    """One JSON digit per bin. The producer guarantees integer counts from 0 to 9."""

    def __init__(self, names):
        labels, self.reorder = _labels(names)
        self.layout = bytearray(b"[[" + b",0],[".join(labels) + b",0]]\n")
        self.digits = bytes.maketrans(bytes(range(10)), b"0123456789")
        # Count each row with a trailing comma. Allowing for the outer '[',
        # the digit index is two less than the cumulative row width.
        widths = [len(label) + 5 for label in labels]
        if min(widths) == max(widths):
            self.column = slice(widths[0] - 2, None, widths[0])
        else:
            self.column = None
            self.positions = tuple(end - 2 for end in accumulate(widths))

    def encode(self, values):
        if self.reorder is not None:
            values = self.reorder(values)
        digits = bytes(values).translate(self.digits)
        if self.column is not None:
            self.layout[self.column] = digits
        else:
            for i, digit in zip(self.positions, digits):
                self.layout[i] = digit
        return bytes(self.layout)


class LedgerWriter:
    """Retain the latest decimal rows for each gateway and tariff band."""

    def __init__(self, names):
        labels, self.reorder = _labels(names)
        rows = [b"[" + tag.replace(b"%", b"%%") + b",%d]" for tag in labels]
        rows[0] = b"[" + rows[0]
        rows[-1] += b"]\n"
        # A gateway sends two registers for each of sixteen meters.
        self.sections = [(slice(i, i + 32), b",".join(rows[i:i + 32]))
                         for i in range(0, len(rows), 32)]
        self.last = [None] * len(self.sections)
        self.encoded = [b""] * len(self.sections)

    def encode(self, values):
        if self.reorder is not None:
            values = self.reorder(values)
        for i, (span, template) in enumerate(self.sections):
            batch = values[span]
            if batch != self.last[i]:
                self.encoded[i] = template % batch
                self.last[i] = batch
        return b",".join(self.encoded)


def _draw(seed):
    uniform = Random(seed).random

    def below(n):
        return int(uniform() * n)

    return below


def _history(seed):
    draw = _draw(seed)
    names = tuple(f"age.{minutes:04d}m" for minutes in range(0, 1440, 5))
    bins = deque(maxlen=len(names))
    phase = draw(7)
    remainder = 0
    frames = []
    for t in range(len(names) + 95):
        # First interval starts at 06:00. Three compressor intervals in seven.
        time_of_day = (72 + t) % 288
        watts = 300 + draw(400)
        if (t + phase) % 7 < 3:
            watts += 2400
        if 72 <= time_of_day < 264:
            watts += 1700 + draw(6001)
        # 1200 W for five minutes is one 100 Wh meter tick.
        ticks, remainder = divmod(remainder + watts, 1200)
        bins.appendleft(ticks)
        if len(bins) == len(names):
            frames.append(tuple(bins))
    return names, frames, HistoryWriter


def _band(period):
    """Select the tariff by the starting half hour, indexed from midnight."""
    if period < 12 or period >= 44:
        return 0
    if 32 <= period < 40:
        return 1
    return 2


def _ledger(seed):
    draw = _draw(seed)
    rates = (12, 32, 20)  # illustrative cents per kWh
    names = tuple(f"{band}/{gateway}{meter:02d}/{field}"
                  for band in ("night", "peak", "shoulder")
                  for gateway in ("A", "B") for meter in range(1, 17)
                  for field in ("charge", "energy"))
    standby = [25 + draw(126) for _ in range(32)]
    active = [240 + draw(1860) for _ in range(32)]
    carry = [0] * 32
    balances = [0] * len(names)
    frames = []
    for period in range(48):
        band = _band(period)
        for gateway in range(2):
            start = 32 * (2 * band + gateway)
            for local in range(16):
                meter = 16 * gateway + local
                watts = standby[meter]
                if band:
                    watts += active[meter] * (10 + draw(91)) // 100
                elif not draw(5):
                    watts += 600
                # One tick per 100 Wh. Post it in the interval it crosses.
                ticks, carry[meter] = divmod(carry[meter] + watts, 200)
                slot = start + 2 * local
                balances[slot] += ticks * rates[band]
                balances[slot + 1] += ticks
            frames.append(tuple(balances))
    return names, frames, LedgerWriter


def cases(seed: int) -> dict[str, tuple]:
    return {"rolling-consumption": _history(seed), "tariff-ledger": _ledger(seed)}
