"""Calculate staging fees in cents for two staggered assembly lines.

One tray of housings pairs with one tray of clips. At the end of each
minute the plant pays a flat fee if more housing trays than clip trays
are complete. Only full trays can leave the lines for packing.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    tray_size = rng.choice((12, 16, 20, 24, 30, 36))
    clips_per_housing = rng.choice((2, 3, 4, 6))
    rate = rng.randint((tray_size + 3) // 4, tray_size // 3)

    # Both lines fill trays at the same rate. The housing line starts
    # about half a tray ahead of the clip line.
    lead = rng.randint(2 * tray_size // 5, 3 * tray_size // 5)
    kits = rng.randrange(tray_size - lead)
    initial_housings = kits + lead
    initial_clips = kits * clips_per_housing + rng.randrange(clips_per_housing)
    return (n, initial_housings, initial_clips, rate, rate * clips_per_housing,
            tray_size, tray_size * clips_per_housing, rng.randint(2, 12))


def total(minutes, initial_housings, initial_clips, housings_per_minute,
          clips_per_minute, housings_per_tray, clips_per_tray, fee_cents):
    cost = 0
    housings = initial_housings
    clips = initial_clips
    for minute in range(minutes):
        housings += housings_per_minute
        clips += clips_per_minute
        if housings // housings_per_tray > clips // clips_per_tray:
            cost += fee_cents
    return cost


def check(minutes, initial_housings, initial_clips, housings_per_minute,
          clips_per_minute, housings_per_tray, clips_per_tray, fee_cents):
    # At each snapshot, count how many clips would clear all full trays.
    waiting_minutes = 0
    for elapsed in range(1, minutes + 1):
        produced = initial_housings + elapsed * housings_per_minute
        needed = (produced // housings_per_tray) * clips_per_tray
        if initial_clips + elapsed * clips_per_minute < needed:
            waiting_minutes += 1
    return waiting_minutes * fee_cents
