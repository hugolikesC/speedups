"""Estimate shipment handling points from carton positions and a zone code.

A small zone code can accompany a fixed 385-carton load. A large label
number can start a short run. Reassigned locals and separate generators
using the same names should preserve every term in the estimate.
"""


def full_load(zone):
    total = 0
    for slot in range(385):
        position = slot + 1
        points = 4 * 12 + 5 * 3
        points = points + zone * position
        points = points + (position + zone)**2
        total += points
    return total


def split_load(zone):
    points = sum(48 + 15 + p * zone + (p + zone)**2 for p in range(1, 193))
    points += sum(48 + 15 + p * zone + (p + zone)**2 for p in range(193, 386))
    return points


def alternate_cartons(zone):
    return sum(
        4 * 12 + 5 * 3 + p * zone + (p + zone)**2
        for p in range(768, 0, -2)
    )


def pallet(layers, zone):
    total = 0
    for layer in range(layers):
        for slot in range(24):
            position = 24 * layer + slot + 1
            total += 63 + position * zone + (position + zone)**2
    return total


def label_run(first, stop, /, zone=2):
    total = 0
    for label in range(first, stop):
        position = label - first + 1
        total += 63 + position * zone + (position + zone)**2
    return total


def manifest(zone=2, *, cartons=385):
    return sum(
        63 + (i + 1) * zone + (i + 1 + zone)**2
        for i in range(cartons)
    )


def cases():
    return [
        (full_load, (0,), {}),
        (full_load, (2,), {}),
        (full_load, (), {"zone": -3}),
        (full_load, (None,), {}),
        (split_load, (2,), {}),
        (split_load, (-3,), {}),
        (alternate_cartons, (1,), {}),
        (alternate_cartons, (False,), {}),
        (pallet, (16, 2), {}),
        (pallet, (17,), {"zone": 2}),
        (pallet, (0, 10**12), {}),
        (label_run, (10**12, 10**12 + 383), {}),
        (label_run, (10**12, 10**12 + 384), {}),
        (label_run, (10**12, 10**12 + 385), {}),
        (label_run, (10**12, 0), {"zone": None}),
        (manifest, (), {}),
        (manifest, (2,), {"cartons": 383}),
        (manifest, (2,), {"cartons": 384}),
        (manifest, (2, 385), {}),
        (manifest, (None,), {"cartons": 0}),
    ]
