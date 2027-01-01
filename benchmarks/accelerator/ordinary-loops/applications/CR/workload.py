"""A rural supply route delivers one food box per stop and optional bulky parcels.

The truck has limits in litres and kilograms. Sum the litres across feasible
pairs of stop and parcel counts for the numerator of the mean load volume.
Each pair counts once regardless of which stops receive the extra parcels.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    box_l = rng.randint(7, 10)
    parcel_l = rng.randint(24, 32)
    box_kg = rng.randint(5, 7)
    parcel_kg = rng.randint(4, 6)
    per_stop = rng.randint(1, 2)

    # Size the truck for a mixed load. Food is denser than the bulky supplies.
    stops = (n * rng.randint(49, 62) + 99) // 100
    parcels = h * rng.randint(26, 38) // 100
    space_l = stops * box_l + parcels * parcel_l + rng.randrange(box_l)
    payload_kg = stops * box_kg + parcels * parcel_kg + rng.randrange(box_kg)
    return n + 1, h, box_l, parcel_l, box_kg, parcel_kg, space_l, payload_kg, per_stop


def total(stop_end, parcel_end, box_l, parcel_l, box_kg, parcel_kg, space_l, payload_kg, per_stop):
    litres = 0
    for stops in range(1, stop_end):
        for parcels in range(parcel_end):
            if (
                stops * box_l + parcels * parcel_l <= space_l
                and stops * box_kg + parcels * parcel_kg <= payload_kg
                and parcels <= per_stop * stops
            ):
                litres += stops * box_l + parcels * parcel_l
    return litres


def check(stop_end, parcel_end, box_l, parcel_l, box_kg, parcel_kg, space_l, payload_kg, per_stop):
    # For a fixed number of parcels the permissible stop counts are consecutive.
    boxes_loaded = parcels_loaded = 0
    for parcels in range(parcel_end):
        first = max(1, (parcels + per_stop - 1) // per_stop)
        by_space = (space_l - parcels * parcel_l) // box_l
        by_weight = (payload_kg - parcels * parcel_kg) // box_kg
        last = min(stop_end - 1, by_space, by_weight)
        if last >= first:
            choices = last - first + 1
            boxes_loaded += (first + last) * choices // 2
            parcels_loaded += parcels * choices
    return boxes_loaded * box_l + parcels_loaded * parcel_l
