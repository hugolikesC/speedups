"""Protective film and shipping crate estimates for stepped shelving."""

from random import Random as _Random


def _backing(seed):
    rng = _Random(seed)
    # Span, widening per bay and height per tier in centimetres.
    span = rng.randint(38, 56)
    gain = rng.randint(1, 3)
    pitch = rng.randint(20, 35)
    bench_area = rng.randint(4500, 7000)
    copies = rng.randint(2, 12)
    return span, gain, pitch, bench_area, copies


def curve(seed, n):
    """Square centimetres of film for n bays in each shelving run."""
    span, gain, pitch, bench_area, copies = _backing(seed)
    width = ("+", span, ("*", gain, "x"))
    height = ("*", pitch, ("+", "x", 1))
    # Larger back panels travel on rollers and need their reverse protected.
    faces = ("if", ">", pitch * gain, pitch * (span + gain),
             pitch * span - bench_area, 2, 1)
    return n, ("*", copies, ("*", ("*", width, height), faces))


def curve_direct(seed, n):
    """Count each panel face using the actual rectangular dimensions."""
    span, gain, pitch, bench_area, copies = _backing(seed)
    total = 0
    for bay in range(n):
        area = (span + gain * bay) * (bay + 1) * pitch
        total += area
        if area > bench_area:
            total += area
    return copies * total


def _packing(seed):
    rng = _Random(seed)
    panels = rng.randint(4, 10)
    capacity = rng.randint(12, 22)
    sleeve_cents = rng.randint(15, 35)
    crate_cents = rng.randint(450, 900)
    return panels, capacity, sleeve_cents, crate_cents


def rounded(seed, n):
    """Packing cost in cents for one shipment each of one through n kits."""
    panels, capacity, sleeve, crate = _packing(seed)
    # Kits share crates within a shipment. Any partial crate costs full price.
    offset = panels + capacity - 1
    kit = panels * sleeve
    return n, panels, offset, capacity, (kit, kit, crate, 0, 0, 0, 0, 0, 0, 0)


def rounded_direct(seed, n):
    """Count individual sleeves and full or partial crates by shipment."""
    panels, capacity, sleeve, crate = _packing(seed)
    total = 0
    for kits in range(1, n + 1):
        pieces = kits * panels
        full, spare = divmod(pieces, capacity)
        total += pieces * sleeve + full * crate
        if spare:
            total += crate
    return total
