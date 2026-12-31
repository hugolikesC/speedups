"""Signed cable length margins for independent installation choices."""


SOURCE = "sum(reel[0] - reel[1] - reel[2] - reel[3] - tray[0] * (tray[1] * tray[2] + tray[3] + detour[0] * detour[1] + detour[2] * detour[3] + finish[0] + finish[1] + finish[2] * finish[3]) for reel in reels for tray in trays for detour in detours for finish in finishes)"


def direct(data):
    reels = data["reels"]
    trays = data["trays"]
    detours = data["detours"]
    finishes = data["finishes"]
    return sum(
        reel[0] - reel[1] - reel[2] - reel[3]
        - tray[0] * (
            tray[1] * tray[2] + tray[3]
            + detour[0] * detour[1] + detour[2] * detour[3]
            + finish[0] + finish[1] + finish[2] * finish[3]
        )
        for reel in reels
        for tray in trays
        for detour in detours
        for finish in finishes
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 stock reels")

    # A fixed integer recurrence keeps the draw sequence portable.
    state = seed % 2147483646 + 1

    def draw(size):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * size // 2147483647

    def straight_run():
        section = (1500, 2000, 2400, 3000)[draw(4)]
        return (1 + draw(8), 4 + draw(25), section, 50 * draw(section // 50))

    lengths = (100000, 150000, 200000, 250000, 300000, 500000)
    reels = tuple(
        (lengths[draw(6)], 50 * draw(20), 50 * draw(20), 500 * draw(3))
        for _ in range(n)
    )
    trays = tuple(straight_run() for _ in range((n + 1) // 2))
    detours = tuple(
        (draw(5), 300 + 100 * draw(28), draw(7), 300 + 50 * draw(13))
        for _ in range((n + 3) // 4)
    )
    finishes = tuple(
        (400 + 50 * draw(43), 400 + 50 * draw(43), draw(3), 500 + 100 * draw(16))
        for _ in range((n + 7) // 8)
    )
    return {"reels": reels, "trays": trays, "detours": detours, "finishes": finishes}
