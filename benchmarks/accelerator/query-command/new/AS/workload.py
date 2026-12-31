"""Film discarded across compatible poster lamination scenarios."""

from bisect import bisect_left


SOURCE = "sum(roll[1] * ((batch[1] + batch[3]) * batch[2] + setup[1] + slot[1]) - batch[0] * batch[1] * batch[2] for batch in batches for roll in rolls if roll[0] >= batch[0] for setup in setups if setup[0] == roll[2] for slot in slots if slot[0] >= roll[1])"


def direct(data):
    batches = data["batches"]
    rolls = data["rolls"]
    setups = data["setups"]
    slots = data["slots"]
    return sum(
        roll[1] * ((batch[1] + batch[3]) * batch[2] + setup[1] + slot[1])
        - batch[0] * batch[1] * batch[2]
        for batch in batches
        for roll in rolls if roll[0] >= batch[0]
        for setup in setups if setup[0] == roll[2]
        for slot in slots if slot[0] >= roll[1]
    )


# A2 and A1 occur more often than the larger display formats.
FORMATS = (
    (297, 420), (420, 594), (420, 594), (420, 594), (500, 700),
    (594, 841), (594, 841), (594, 841), (610, 914), (700, 1000),
    (762, 1016), (841, 1189), (914, 1219), (1016, 1524),
)
WEB_WIDTHS = (305, 330, 432, 457, 508, 610, 635, 762, 914, 1067, 1270)
MACHINE_WIDTHS = (457, 635, 762, 914, 1067, 1270, 1600)
EDGE_LOSS = (0, 0, 4, 6, 8, 8, 12, 16)
GRADES = (1, 1, 1, 1, 2, 2, 2, 3, 3, 4, 5, 6)


def generate(seed, n):
    # Fixed integer recurrence so the same seed selects the same records.
    state = seed % 2147483646 + 1
    # Spread nearby seeds across the format list even for a single batch.
    for _ in range(3):
        state = state * 48271 % 2147483647

    def draw(bound):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * bound // 2147483647

    batches, rolls, setups, slots = [], [], [], []
    for serial in range(1, n + 1):
        width, height = FORMATS[draw(len(FORMATS))]
        copies = 1 + draw(18) + draw(18)
        batches.append((width, height, copies, 3 + draw(10)))

        # A recorded run uses a suitable roll, occasionally one size wider.
        trim = EDGE_LOSS[draw(len(EDGE_LOSS))]
        reel = bisect_left(WEB_WIDTHS, width + trim)
        if reel + 1 < len(WEB_WIDTHS) and draw(5) == 0:
            reel += 1
        full = WEB_WIDTHS[reel]
        grade = GRADES[draw(len(GRADES))]
        rolls.append((full - trim, full, grade, serial))

        proofs = 1 + draw(3)
        proof_length = proofs * (60 + 10 * grade + 5 * draw(9))
        setups.append((grade, proof_length, proofs, serial))

        machine = bisect_left(MACHINE_WIDTHS, full)
        capacity = MACHINE_WIDTHS[machine + draw(min(3, len(MACHINE_WIDTHS) - machine))]
        speed = 500 * (6 + draw(15))
        threading = 200 + capacity // 5 + 25 * draw(10)
        slots.append((capacity, threading, speed, serial))

    # Each archive has its own order. Compatibility depends on fields alone.
    for archive in (rolls, setups, slots):
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            archive[i], archive[j] = archive[j], archive[i]

    return {
        "batches": tuple(batches),
        "rolls": tuple(rolls),
        "setups": tuple(setups),
        "slots": tuple(slots),
    }
