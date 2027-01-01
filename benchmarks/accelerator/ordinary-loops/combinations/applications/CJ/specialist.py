"""Count shuttle passengers by removing complete three-week blocks.

Adding 21 days extends the minibus phase by seven days and the coach
phase by fourteen. The coach still starts on the same weekday. Each
block therefore adds one minibus week and two coach weeks, regardless
of the season's starting weekday.
"""


def total(n, requests, start, minibus, coach):
    if not n:
        return 0

    blocks, days = divmod(n, 21)
    week = requests[start:] + requests[:start]
    small = [d if d < minibus else minibus for d in week]
    large = [d if d < coach else coach for d in week]
    riders = blocks * (sum(small) + 2 * sum(large))

    # At most six minibus days remain. Keep the coach on the same calendar
    # by starting its slice at the handover, even when the first phase is empty.
    if days:
        handover = days // 3
        riders += sum(small[:handover]) + sum((large * 3)[handover:days])
    return riders
