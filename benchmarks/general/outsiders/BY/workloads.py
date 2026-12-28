"""Expand printhead diagnostic codes into ordered inspection reports."""

from random import Random


def label():
    return (
        "Full nozzle checks on four-channel and six-channel printers",
        "Short printhead maintenance reports with selective retries",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    banks = 8 + pick(3)
    outcomes = ("pass", "faint", "streaked", "blank")
    records = tuple(
        ("Channel", str(channel), "bank", str(bank), outcome)
        for channel in range(1, 7)
        for bank in range(1, banks + 1)
        for outcome in outcomes
    )

    inspections = []
    for _ in range(128):
        channels = 6 if pick(4) == 0 else 4
        report = []
        for test in range(channels * banks):
            status = 1 + pick(3) if pick(200) == 0 else 0
            report.append(4 * test + status)
        inspections.append(tuple(report))

    repairs = []
    for _ in range(128):
        channel = pick(6)
        count = 1 + pick(5)
        first = pick(banks - count + 1)
        report = []
        for bank in range(first, first + count):
            base = 4 * (channel * banks + bank)
            for _ in range(3):
                status = 0 if pick(2) == 0 else 1 + pick(3)
                report.append(base + status)
                if status == 0:
                    break
        repairs.append(tuple(report))

    return {
        "ordinary": ("notices", records, tuple(inspections)),
        "adverse": ("notices", records, tuple(repairs)),
    }


def special(payload):
    """Share exact completed reports within a job, including mixed sequences."""
    tag, records, batches = payload
    if tag == "notices":
        convert = " ".join
    elif tag == "kits":
        convert = sum
    elif tag == "rgb":
        convert = bytes.hex
    else:
        raise ValueError("unknown conversion")
    lookup = tuple(map(convert, records)).__getitem__
    cache = {}
    output = []
    for codes in batches:
        report = cache.get(codes)
        if report is None:
            report = tuple(map(lookup, codes))
            cache[codes] = report
        output.append(report)
    return tuple(output)
