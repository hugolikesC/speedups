"""Count control codes, printable ASCII characters and high bytes in a terminal capture."""


def solve(data, seed):
    controls = 0
    printable = 0
    high = 0
    for x in data:
        if x < 32 or x == 127:
            controls += 1
        elif x < 127:
            printable += 1
        else:
            high += 1
    return controls, printable, high


def control(data, seed):
    table = b"\x00" * 32 + b"\x01" * 95 + b"\x00" + b"\x02" * 128
    categories = data.translate(table)
    controls = categories.count(0)
    printable = categories.count(1)
    return controls, printable, len(data) - controls - printable
