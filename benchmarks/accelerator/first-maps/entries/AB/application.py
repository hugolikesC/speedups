"""Locate edit markers in a tiled waveform preview."""

from itertools import repeat
from operator import rshift


def label():
    return "Waveform preview tile for a sound edit marker"


def unique(seed, n):
    # A regular navigation grid with a project-specific origin and spacing.
    origin = seed - 1
    step = 12_000 + seed % 36_000
    return tuple(range(origin, origin + n * step, step))


def convert(item):
    # Each tile covers 256 columns of 256 sample frames.
    return item // 65_536


def fast(items):
    return tuple(map(rshift, items, repeat(16)))
