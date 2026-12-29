"""Prepare dual-unit length labels for individually numbered rolls of trim."""

import math


def label():
    return "Dual-unit length labels for decorative trim"


def make(seed, n, k):
    """Create roll tickets with a fixed-width serial and a supplier length."""
    units = (("mm", "MM.", "millimetres", "Millimeters"),
             ("cm", "CM.", "centimetres", "Centimeters"),
             ("m", "M.", "Metres", "meters"),
             ("in", "IN.", "inches", "Inch"),
             ("ft", "FT.", "feet", "Foot"),
             ("yd", "YD.", "yards", "Yard"))
    steps = (500, 50, 1, 25, 2, 1)
    tickets = []
    for i in range(n):
        row, slot = divmod(i % k, 6)
        family = (slot + seed) % 6
        count = 48 + (73 * row + 149 * family + 113 * seed) % 2048
        q = count * steps[family]
        unit = units[family][(seed + family + row // 7) % 4]
        tickets.append(f"R{seed:010d}{i + 1:04d} {q // 100}.{q % 100:02d} {unit}")
    return tuple(tickets)


def prepare(item):
    """Strip the fifteen-character serial and the space following it."""
    return item[16:]


def _scale(unit):
    """Micrometres in one hundredth of the named unit."""
    name = unit.lower().removesuffix(".")
    if name in ("mm", "millimetre", "millimetres", "millimeter", "millimeters"):
        return 10
    if name in ("cm", "centimetre", "centimetres", "centimeter", "centimeters"):
        return 100
    if name in ("m", "metre", "metres", "meter", "meters"):
        return 10000
    if name in ("in", "inch", "inches"):
        return 254
    if name in ("ft", "foot", "feet"):
        return 3048
    if name in ("yd", "yard", "yards"):
        return 9144
    raise ValueError(unit)


def _inches(ticks):
    whole, part = divmod(ticks, 16)
    if not part:
        return f"{whole} in"
    divisor = math.gcd(part, 16)
    fraction = f"{part // divisor}/{16 // divisor} in"
    return f"{whole} {fraction}" if whole else fraction


def finish(value):
    """Round the original length independently for each measuring system."""
    amount, unit = value.split(" ")
    um = int(amount.replace(".", "")) * _scale(unit)
    tenths = (um + 50) // 100
    ticks = (um * 16 + 12700) // 25400
    feet, tail = divmod(ticks, 192)
    return f"{tenths // 10}.{tenths % 10} mm / {feet} ft {_inches(tail)}"


def fast(items):
    """Reuse labels, unit conversions and reduced inch fractions within a job."""
    labels = {}
    scales = {}
    endings = [None] * 192
    result = []
    for item in items:
        value = item[16:]
        line = labels.get(value)
        if line is None:
            amount, unit = value.split(" ")
            scale = scales.get(unit)
            if scale is None:
                scales[unit] = scale = _scale(unit)
            um = int(amount.replace(".", "")) * scale
            tenths = (um + 50) // 100
            feet, tail = divmod((um * 16 + 12700) // 25400, 192)
            ending = endings[tail]
            if ending is None:
                endings[tail] = ending = _inches(tail)
            labels[value] = line = f"{tenths // 10}.{tenths % 10} mm / {feet} ft {ending}"
        result.append(line)
    return tuple(result)
