"""Scheduled sponsor exposure along a music venue's ribbon displays."""

SOURCE = "sum((section[1] - section[2]) * spot[1] * spot[2] * booking[2] for booking in bookings for spot in spots if spot[0] == booking[0] for section in sections if section[0] != booking[1])"


def generate(seed, n):
    """Build display sections, programme reels and concert bookings."""
    state = seed & 4294967295

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 4294967295
        return (state * limit) >> 32

    zones = min(n, 8, max(2, (n + 5) // 6))
    reels = max(1, (n + 3) // 6)
    sections = []
    spots = []
    bookings = []
    for i in range(n):
        # The longer seating banks have more individual display sections.
        zone = i % zones if i < 2 * zones else min(draw(zones), draw(zones))
        span_cm = 75 + 25 * draw(18)
        gap_cm = 2 * draw(11)
        sections.append((zone, span_cm, gap_cm, i + 1))

        # Establish a core schedule for every reel before adding extra spots
        # and more bookings for the frequently used programmes.
        reel = i % reels if i < 2 * reels else draw(reels)
        seconds = (5, 10, 15, 20, 30)[draw(5)]
        spots.append((reel, seconds, 1 + draw(3), i + 1))

        programme = i % reels if i < 2 * reels else min(draw(reels), draw(reels))
        # The usual stage position obscures zone zero.
        closed = i if i < zones else (0 if draw(5) < 3 else draw(zones))
        bookings.append((programme, closed, 1 + draw(3), i + 1))

    return {"bookings": tuple(bookings), "spots": tuple(spots), "sections": tuple(sections)}


def direct(data):
    bookings = data["bookings"]
    spots = data["spots"]
    sections = data["sections"]
    return sum((section[1] - section[2]) * spot[1] * spot[2] * booking[2]
               for booking in bookings for spot in spots if spot[0] == booking[0]
               for section in sections if section[0] != booking[1])
