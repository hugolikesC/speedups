"""Stored-frame eligibility and battery margins for a camera rental fleet."""

from random import Random


def _margin():
    frames, awake, review, flashes = (("col", 1, k) for k in range(4))
    idle_mw, flash_mj = ("col", 0, 2), ("col", 0, 3)
    shutter_mj, screen_mw = ("col", 2, 2), ("col", 2, 3)
    rating, health, count = (("col", 3, k) for k in range(3))

    # One mWh equals 3600 mJ. Health is a percentage.
    available = ("*", ("*", 36, rating), ("*", health, count))
    operating = ("+", ("*", awake, idle_mw), ("*", review, screen_mw))
    captures = ("+", ("*", frames, shutter_mj), ("*", flashes, flash_mj))
    return ("-", available, ("+", operating, captures))


def generate(seed, n):
    """Compare camera kits, shoot briefs, power grips and battery sets."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 shoot briefs")
    rng = Random(seed)

    def draw(limit):
        return (rng.getrandbits(32) * limit) >> 32

    grip_count = (n + 31) // 32
    families = min(8, grip_count)
    sockets = min(5, grip_count)

    def kit(model):
        card_mib = 1024 * (16 << draw(4))
        frame_mib = 12 + 4 * model
        # Keep a tenth of the card free and quote whole blocks of 50 frames.
        slots = 50 * (9 * card_mib // (10 * frame_mib * 50))
        standby_mw = 800 + 100 * model + 50 * draw(9)
        flash_mj = 1000 + 500 * draw(7)
        return model, slots, standby_mw, flash_mj

    def shoot():
        quarters = 4 + draw(37)
        frames = quarters * (10, 25, 50, 75, 100)[draw(5)]
        awake = 900 * quarters
        review = frames * draw(5)
        flashes = frames * draw(7) // 10
        return frames, awake, review, flashes

    def grip(i):
        model = i % families
        socket = i % sockets
        shutter_mj = 4000 + 550 * model + 100 * draw(16)
        screen_mw = 500 + 80 * model + 50 * draw(13)
        return model, socket, shutter_mj, screen_mw

    def battery(socket):
        rating = 7500 + 1400 * socket + 500 * draw(9)
        return rating, 65 + draw(36), 1 + draw(4), socket

    kits = tuple(kit(i % families) for i in range((n + 3) // 4))
    briefs = tuple(shoot() for _ in range(n))
    grips = tuple(grip(i) for i in range(grip_count))
    batteries = tuple(battery(i % sockets) for i in range((n + 7) // 8))
    edges = ((0, 1, ">=", 0), (0, 0, "==", 0), (2, 1, "==", 3))
    return (kits, briefs, grips, batteries), edges, 0, _margin()
