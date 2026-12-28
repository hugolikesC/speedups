"""Live empty-pallet requirements while a loading dock revises its day plan."""

from random import Random


def label():
    return ("Reschedule pallet returns and pickups within each hour",
            "Rebook pallet movements across the full depot day")


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    slots = ["."] * 144
    for hour in range(12):
        free = list(range(12 * hour, 12 * hour + 12))
        # More pickups near opening, more returns near closing.
        return_rate = 4 if hour < 4 else (6 if hour >= 8 else 5)
        for _ in range(7 + draw(3)):
            i = free.pop(draw(len(free)))
            slots[i] = "(" if draw(10) < return_rate else ")"
    initial = "".join(slots)

    def reschedule(window):
        plan = list(initial)
        edits = []
        for start in range(0, len(plan), window):
            occupied, vacant = [], []
            for i in range(start, start + window):
                (vacant if plan[i] == "." else occupied).append(i)
            for _ in range(window // 4):
                a, b = draw(len(occupied)), draw(len(vacant))
                old, new = occupied[a], vacant[b]
                edits.append((old, "."))
                edits.append((new, plan[old]))
                plan[new], plan[old] = plan[old], "."
                occupied[a], vacant[b] = new, old
        return "text", initial, tuple(edits)

    return {"ordinary": reschedule(12), "adverse": reschedule(144)}


def _cuts(block):
    # A cut counts returns to its left and pickups to its right.
    value = block.count(")")
    counts = bytearray([value])
    for ch in block:
        value += (ch == "(") - (ch == ")")
        counts.append(value)
    return counts


def special(payload):
    """Maintain cut counts in byte-sized blocks and combine them in time order."""
    tag, initial, edits = payload
    if tag != "text":
        raise ValueError("expected a slot plan")
    if not edits:
        return ()
    alphabet = bytes(range(256))
    up = alphabet[1:] + alphabet[:1]
    down = alphabet[-1:] + alphabet[:-1]
    plan = list(initial)
    blocks = [_cuts(initial[i:i + 255]) for i in range(0, len(plan), 255)]
    minima = [min(c) for c in blocks]
    totals = [(c[0] - low, c[-1] - low) for c, low in zip(blocks, minima)]
    answers = []
    for i, new in edits:
        old = plan[i]
        if old != new:
            plan[i] = new
            block, pos = divmod(i, 255)
            cut = pos + 1
            counts = blocks[block]
            if old == ")":
                counts[:cut] = counts[:cut].translate(down)
            elif new == ")":
                counts[:cut] = counts[:cut].translate(up)
            if old == "(":
                counts[cut:] = counts[cut:].translate(down)
            elif new == "(":
                counts[cut:] = counts[cut:].translate(up)

            # Every cut changes by at most one, so the minimum does too.
            low = minima[block]
            if low and low - 1 in counts:
                low -= 1
            elif low not in counts:
                low += 1
            minima[block] = low
            totals[block] = counts[0] - low, counts[-1] - low

        if len(totals) == 1:
            answers.append(totals[0])
        else:
            purchases = stock = 0
            for needed, left in totals:
                if needed > stock:
                    purchases += needed - stock
                    stock = left
                else:
                    stock += left - needed
            answers.append((purchases, stock))
    return tuple(answers)
