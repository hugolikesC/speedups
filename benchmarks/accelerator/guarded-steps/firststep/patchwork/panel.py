"""Eight synthetic streams of exactly one million uncompressed bytes each.

Call inputs(1) or inputs(2) to construct a fresh panel entirely in memory.
Each turn changes physical settings or test patterns as well as the locations
of isolated disturbances. The first four sources repeat a short unit with
a few local changes. The last four concatenate long stretches whose units
change at natural boundaries. The capture window can end partway through
the last unit. All multibyte samples use explicit little-endian order.
"""

from random import Random
from struct import pack


SIZE = 1_000_000


def _fill(unit, size=SIZE):
    whole, tail = divmod(size, len(unit))
    return unit * whole + unit[:tail]


def _events(source, turn, width, count, span=1):
    """Place disturbances in disjoint windows of complete records.

    Each source and turn uses its own integer seed. Reserve one ordinary
    record before each change and room for the longest possible disturbance.
    Choosing offsets with integer arithmetic avoids rounding at boundaries.
    """
    rng = Random(938_927 * source + 41_813 * turn)
    records = SIZE // width
    for j in range(count):
        start = records * j // count + 1
        stop = records * (j + 1) // count - span + 1
        yield width * (start + rng.getrandbits(32) % (stop - start))


def _stages(groups, final):
    """Switch after complete cycles and fill the remaining time with the last mode."""
    prefix = b"".join(unit * cycles for unit, cycles in groups)
    if len(prefix) >= SIZE:
        raise ValueError("last operating mode has no room")
    return prefix + _fill(final, SIZE - len(prefix))


def _rooms(turn):
    """A building logger reads four temperature probes and four humidity channels.

    Signed temperature words give tenths of a degree and humidity takes one
    byte per room. Successive calibration checks perturb one probe for a
    single polling interval while the other rooms remain at steady readings.
    """
    temperatures = [182 + 3 * turn, 206 - turn, 215 + turn, 197 - 2 * turn]
    humidity = bytes([41, 54 - turn, 47, 50 + turn])
    unit = pack("<4h", *temperatures) + humidity
    data = bytearray(_fill(unit))
    shifts = (9, -6, 13, -12, 4)
    for j, at in enumerate(_events(1, turn, len(unit), len(shifts))):
        probe = (j + turn) % 4
        pos = at + 2 * probe
        data[pos:pos + 2] = pack("<h", temperatures[probe] + shifts[j])
    return bytes(data)


def _trim(turn):
    """A loom reads one yarn color number per pick of a reversible border.

    The normal repeat mirrors five unequal stripes around a central band.
    At a few reel joins a substitute yarn replaces the inner accent color
    for one to three whole repeats. The rest of the border stays aligned.
    """
    accent = 27 + 6 * turn
    stripes = [(3, 5), (16, turn), (accent, 4), (7, 3), (81, 2 + turn)]
    side = b"".join(bytes([color]) * length for color, length in stripes)
    unit = side + bytes([99]) * (5 + turn) + side[::-1]
    data = bytearray(_fill(unit))
    for j, at in enumerate(_events(2, turn, len(unit), 6, 3)):
        alternate = unit.replace(bytes([accent]), bytes([42 + j]))
        end = at + len(unit) * (1 + j % 3)
        data[at:end] = alternate * (1 + j % 3)
    return bytes(data)


def _display(turn):
    """A four-digit price display refreshes a packed segment register.

    Bits zero through six drive individual segments and bit seven lights
    the decimal point after the second digit. Brief self-checks show four
    equal digits for several frames before the ordinary price returns.
    """
    digits = (63, 6, 91, 79, 102, 109, 125, 7, 127, 111)

    def frame(value):
        codes = [digits[value // place % 10] for place in (1000, 100, 10, 1)]
        codes[1] |= 128
        return bytes(codes)

    data = bytearray(_fill(frame(1265 + 229 * turn)))
    for j, at in enumerate(_events(3, turn, 4, 4, 7)):
        code = (turn + 3 * j) % 10
        run = frame(code * 1111) * (4 + j)
        data[at:at + len(run)] = run
    return bytes(data)


def _scope(turn):
    """An oscilloscope records a triangular reference signal as signed samples.

    Each cycle rises and falls by a constant integer step. During the
    capture the test fixture briefly attenuates or inverts the reference.
    Neither intervention shifts the following zero crossings.
    """
    half = 31 + 4 * turn

    def cycle(gain):
        values = [(half - 2 * abs(i - half)) * gain for i in range(2 * half)]
        return pack(f"<{2 * half}h", *values)

    unit = cycle(720)
    data = bytearray(_fill(unit))
    gains = (360, -720, 180, -360, 540, 90, -180)
    for at, gain in zip(_events(4, turn, len(unit), len(gains)), gains):
        data[at:at + len(unit)] = cycle(gain)
    return bytes(data)


def _crossing(turn):
    """One byte records the active signal lamps each second at a crossing.

    Two vehicle directions have separate green and amber bits. A pedestrian
    phase follows both directions. Zero represents an all-red clearance.
    Changes to the timing plan wait until the current cycle has finished.
    """
    def plan(main, side, walk):
        phases = [(1, main), (2, 3), (0, 2), (4, side), (8, 3),
                  (0, 2), (16, walk), (0, 3)]
        return b"".join(bytes([lamps]) * span for lamps, span in phases)

    return _stages([
        (plan(37 + turn, 19, 12), 1863),
        (plan(68, 24 + turn, 18), 2091),
        (plan(41, 39, 21 + turn), 1624),
        (plan(23, 13 + turn, 9), 2355),
    ], plan(51 + turn, 34, 16))


def _charts(turn):
    """A monochrome scanner captures vertical calibration bars in five crops.

    Crops have different pixel widths. In each crop a row of stepped gray
    levels or a smooth gradient repeats down the chart. The second session
    changes the position of the edges and the direction of the gradient.
    """
    def bars(width, step, levels):
        return bytes(levels[((x + turn * 5) // step) % len(levels)] for x in range(width))

    ramp = bytes(255 * i // 910 for i in range(911))
    return _stages([
        (bars(589, 19, [24, 226]), 271),
        (ramp if turn == 1 else ramp[::-1], 305),
        (bars(384, 8, [0, 64, 128, 192, 255]), 182),
        (bars(725, 29, [97, 137, 101]), 221),
    ], bars(673, 31, [0, 253, 192, 47]))


def _engraving(turn):
    """A plotter traces batches of closed contours using signed X and Y steps.

    Each half contour is followed by its point reflection, bringing the
    tool exactly back to the origin. Later batches use different outlines,
    and the second session engraves at a larger scale.
    """
    def contour(steps):
        path = steps + [(-x, -y) for x, y in steps]
        return b"".join(pack("<bb", x * turn, y * turn) for x, y in path)

    return _stages([
        (contour([(3, 0)] * 5 + [(0, 2)] * 7), 3701),
        (contour([(2, 1), (2, -1)] * 4 + [(0, 1)] * 9), 3207),
        (contour([(3, 1), (1, 3), (-1, 3), (-3, 1)] * 2), 4354),
        (contour([(1, 2)] * 13 + [(-2, 1)] * 9), 2569),
    ], contour([(4, 0), (0, 1)] * 5 + [(-1, 2)] * 3))


def _loopback(turn):
    """A serial fixture changes transmitters during a cable continuity test.

    A frame carries a start marker, port number, payload size and a pattern.
    Idle high bytes separate transmissions. Successive tests exercise bit
    alternation, a walking bit, adjacent levels and two wider sweeps.
    """
    def frame(port, pattern, idle):
        return bytes([126, port + 8 * turn, len(pattern)]) + pattern + b"\xff" * idle

    walking = bytes(1 << ((i + turn) % 8) for i in range(24))
    adjacent = bytes(i ^ (i >> 1) for i in range(63))
    return _stages([
        (frame(1, b"\x55\xaa" * 5, 9), 8311),
        (frame(2, walking, 4), 5279),
        (frame(3, adjacent, 13), 2497),
        (frame(4, bytes(range(127, 0, -1)), 2), 1671),
    ], frame(5, bytes(range(0, 256, 3)), 17))


def inputs(turn):
    """Return a fresh ordered mapping from p1 through p8 to raw byte strings."""
    if type(turn) is not int or turn not in (1, 2):
        raise ValueError("turn must be 1 or 2")
    sources = (_rooms, _trim, _display, _scope, _crossing, _charts, _engraving, _loopback)
    return {f"p{i}": make(turn) for i, make in enumerate(sources, 1)}
