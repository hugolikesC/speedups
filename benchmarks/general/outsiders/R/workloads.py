"""Keep saved table views aligned with column swaps in an import macro."""

from random import Random


# The table format groups related fields in sections of eight columns.
WIDTH = 8


def label():
    return ("Updating column references across a catalog of saved table views",
            "Checking one saved view after a short set of import corrections")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def view(section):
        # Two shared identifiers, one other common field and local readings.
        first = section * WIDTH
        choices = list(range(first, first + WIDTH))
        fields = [0, 1, 2 + pick(WIDTH - 2)]
        for _ in range(3 + pick(WIDTH - 2)):
            fields.append(choices.pop(pick(len(choices))))
        return bytes(fields)

    focus = 1 + pick(7)
    single = view(focus)
    catalog = single + b"".join(view(1 + pick(7)) for _ in range(47 + pick(25)))

    # Each section arrives in a different order. The importer records swaps
    # working from its last column to its first, omitting stationary fields.
    script = []
    corrections = []
    focused = []
    for section in range(8):
        base = section * WIDTH
        begin = len(script)
        for j in range(WIDTH - 1, 0, -1):
            partner = pick(j + 1)
            if partner != j:
                script.append(bytes((base + j, base + partner)))
        if len(script) == begin:
            continue
        # The reviewer changes which column a recorded step should exchange.
        for _ in range(1 + pick(4)):
            slot = begin + pick(len(script) - begin)
            anchor = script[slot][0]
            other = base + pick(WIDTH - 1)
            if other >= anchor:
                other += 1
            edit = slot, bytes((anchor, other))
            corrections.append(edit)
            if section == focus:
                focused.append(edit)

    initial = tuple(script)
    return {
        "ordinary": ("keys", catalog, initial, tuple(corrections)),
        "adverse": ("keys", single, initial, tuple(focused)),
    }


def special(payload):
    """Rebuild just the affected section while the swaps remain independent."""
    kind, source, program, edits = payload
    if kind != "keys":
        raise ValueError("expected column exchanges")
    if not program:
        return (source,)

    identity = bytes(range(256))
    lookup = bytearray(identity)
    current = list(program)
    groups = [[] for _ in range(256 // WIDTH)]
    separate = True

    # A swap prepended to a suffix exchanges two entries of its lookup.
    # Collect the slots for each section in this same reverse order.
    for slot in range(len(current) - 1, -1, -1):
        a, b = current[slot]
        lookup[a], lookup[b] = lookup[b], lookup[a]
        if a // WIDTH == b // WIDTH:
            groups[a // WIDTH].append(slot)
        else:
            separate = False

    answers = [source.translate(lookup)]
    for slot, pair in edits:
        old = current[slot]
        current[slot] = pair
        if pair == old or pair == old[::-1]:
            answers.append(answers[-1])
            continue

        section = old[0] // WIDTH
        if separate and section == pair[0] // WIDTH == pair[1] // WIDTH:
            start = section * WIDTH
            stop = start + WIDTH
            lookup[start:stop] = identity[start:stop]
            for index in groups[section]:
                a, b = current[index]
                lookup[a], lookup[b] = lookup[b], lookup[a]
        else:
            # A slot changed section or an exchange crosses a boundary.
            # From here on, use the complete script for every changed version.
            separate = False
            lookup[:] = identity
            for a, b in reversed(current):
                lookup[a], lookup[b] = lookup[b], lookup[a]
        answers.append(source.translate(lookup))
    return tuple(answers)
