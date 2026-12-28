"""Independent geometric checks for the press tickets."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


spec = spec_from_file_location("print_layout", Path(__file__).with_name("workload.py"))
workload = module_from_spec(spec)
spec.loader.exec_module(workload)


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


class IndexedTicket:
    """Allow explicit nonnegative integer reads only."""

    def __init__(self, fields):
        self.fields = fields

    def __getitem__(self, index):
        require(type(index) is int and 0 <= index < 12, "invalid read")
        return self.fields[index]

    def forbidden(self, *args):
        raise AssertionError("whole-ticket operation")

    __iter__ = __len__ = __hash__ = __eq__ = __ne__ = __bool__ = forbidden


def reference(ticket):
    w, h, side, end, x, y, bleed, gap, rotate, mode, pages, copies = ticket

    def place(span, margin, length):
        position = margin
        count = 0
        while position + length <= span - margin:
            count += 1
            position += length + gap
        return count

    x = (x, x, x + x)[mode] + bleed + bleed
    y += bleed + bleed
    choices = [(x, y), (y, x)] if rotate else [(x, y)]
    best = 0
    result = (0,) * 6
    for rotated, (width, height) in enumerate(choices):
        horizontal = place(w, side, width)
        vertical = place(h, end, height)
        capacity = horizontal * vertical
        if capacity <= best:
            continue
        best = capacity
        per_piece = (1, 2, 4)[mode]
        pieces = len(range(0, pages, per_piece))
        stacks = len(range(0, copies, capacity))
        result = (horizontal, vertical, rotated, (-pages) % per_piece,
                  pieces * stacks, pieces * ((-copies) % capacity))
    return result


def valid(row):
    require(type(row) is tuple and len(row) == 12, "ticket shape")
    require(all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row), "field type")
    w, h, sx, sy, x, y, b, g, turn, mode, pages, copies = row
    require(0 <= 2 * sx < w and 0 <= 2 * sy < h, "margins")
    require(min(x, y, pages, copies) > 0 and min(b, g) >= 0, "dimensions")
    require(turn in (0, 1) and mode in (0, 1, 2), "options")


def compare(rows, requests=()):
    require(type(rows) is tuple and type(requests) is tuple and not requests, "payload")
    expected = []
    for row in rows:
        valid(row)
        wanted = reference(row)
        expected.append(wanted)
        for value in (workload.compute(row), workload.compute(IndexedTicket(row))):
            require(type(value) is tuple and all(type(x) is int for x in value)
                    and value == wanted, (row, value, wanted))
    start = workload.special(rows, requests)
    require(type(start) is tuple and start == tuple(expected), "batch values")
    require(all(type(a) is tuple and all(type(v) is int for v in a) for a in start), "batch types")
    require(workload.special(rows[::-1], requests) == tuple(reversed(expected)), "order")
    require(start == tuple(expected), "saved reply")
    return start


def boundaries():
    flat = (320, 450, 5, 8, 148, 210, 3, 2, 1, 0, 1, 5)
    folded = (320, 450, 5, 8, 148, 210, 3, 2, 0, 2, 9, 5)
    locked = (112, 80, 0, 0, 70, 90, 0, 0, 0, 1, 3, 1)
    turn = locked[:8] + (1,) + locked[9:]
    fixtures = compare((flat, folded, locked, turn, folded))
    require(fixtures == ((2, 2, 0, 0, 2, 3), (1, 2, 0, 3, 9, 3), (0,) * 6,
                         (1, 1, 1, 1, 2, 0), (1, 2, 0, 3, 9, 3)), "worked tickets")

    # Check one millimetre either side of grid boundaries in both axes.
    tests = []
    for mode, rotation, cols, down, dx, dy in product(
            range(3), range(2), (1, 2, 3), (1, 2, 3), (-1, 0, 1), (-1, 0, 1)):
        w = (106 if mode == 2 else 53) * cols + 4 * cols + 3 * (cols - 1) + 10 + dx
        h = 71 * down + 4 * down + 3 * (down - 1) + 14 + dy
        tests.append((w, h, 5, 7, 53, 71, 2, 3, rotation, mode, 8 + dx, cols * down + dy + 1))
    compare(tuple(tests))
    return len(tests)


def main():
    print(boundaries(), "grid boundaries and five hand-checked tickets passed")
    previous = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        require(type(cases) is dict and tuple(cases) == ("ordinary", "adverse"), "case order")
        for name, data in cases.items():
            require(type(data) is tuple and len(data) == 2, "job")
            rows, requests = data
            require(128 <= len(rows) <= 768, "job size")
            values = compare(rows, requests)
            require(previous.get(name) != values, "seed variation")
            previous[name] = values
            require({v[2] for v in values} == {0, 1}, "rotation outcomes")
            require({r[9] for r in rows} == {0, 1, 2}, "print modes")
            print(seed, name, len(rows), "tickets,", sum(v[0] == 0 for v in values), "reroutes")
        require(workload.cases(seed) == cases, "repeatability")
    print("All full answers, exact types and independent placement checks passed")


if __name__ == "__main__":
    main()
