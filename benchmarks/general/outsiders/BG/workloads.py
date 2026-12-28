"""Preview optional exhibit image packs for an offline museum kiosk."""

from random import Random


def label():
    return (
        "Revise and reorder gallery image packs within a kiosk storage budget",
        "Re-export every gallery while adjusting the global image quality",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def export():
        return tuple(-320 - pick(1001) for _ in range(9 + pick(7)))

    def offset(index):
        return sum(len(part) for part in galleries[:index])

    galleries = [export() for _ in range(28)]
    original = tuple(x for part in galleries for x in part)
    budget = (240 * 1024, 0)
    edits = [(0, 0, (), True)]
    for revision in range(10):
        index = pick(len(galleries))
        at = offset(index)
        old = galleries[index]
        new = export()
        edits.append((at, len(old), new, True))

        # Request a higher resolution for one featured exhibit.
        pos = pick(len(new))
        high = (new[pos] - 100 - pick(700),)
        edits.append((at + pos, 1, high, True))
        galleries[index] = new[:pos] + high + new[pos + 1:]

        if revision % 3 == 2:
            # Move a gallery as one user action with no intermediate preview.
            group = galleries.pop(index)
            edits.append((at, len(group), (), False))
            dest = (index + 1 + pick(len(galleries))) % (len(galleries) + 1)
            edits.append((offset(dest), 0, group, True))
            galleries.insert(dest, group)

    profiles = []
    for percent in range(76, 128, 3):
        # Each export comes from the original assets, independent of prior edits.
        packed = tuple(-((-item * percent + 50) // 100) for item in original)
        profiles.append((0, len(original), packed, True))
    return {
        "ordinary": ("stock", budget, original, tuple(edits)),
        "adverse": ("stock", budget, original, tuple(profiles)),
    }


def special(payload):
    """Maintain the sum of a prefix and repair its boundary on each preview."""
    tag, (capacity, missed), data, requests = payload
    if tag != "stock":
        raise ValueError(tag)
    live = list(data)
    net = capacity + sum(data)
    largest = max(data, default=0)
    cut, balance = len(data), net
    dirty = True
    replies = []
    for at, drop, put, read in requests:
        if drop or put:
            stop = at + drop
            change = sum(put) - sum(live[at:stop])
            net += change
            if put:
                largest = max(largest, max(put))
            # Keep balance equal to capacity + sum(live[:cut]), even mid-edit.
            if stop <= cut:
                cut += len(put) - drop
                balance += change
            elif at < cut:
                balance -= sum(live[at:cut])
                cut = at
            live[at:stop] = put
            dirty = True

        if not read:
            continue
        if dirty:
            if largest > 0 or capacity < 0:
                # Positive credits invalidate monotonicity of prefix demand.
                free = capacity
                for delta in live:
                    if free + delta >= 0:
                        free += delta
            elif net >= 0:
                cut, balance = len(live), net
                free = net
            else:
                while balance < 0:
                    cut -= 1
                    balance -= live[cut]
                while balance + live[cut] >= 0:
                    balance += live[cut]
                    cut += 1

                # The first pack that fails is at cut. Smaller packs may fit.
                free = balance
                i = cut + 1
                while free + largest >= 0 and i < len(live):
                    if free + live[i] >= 0:
                        free += live[i]
                    i += 1
            answer = (free, missed + free - net)
            dirty = False
        replies.append(answer)
    return tuple(replies), tuple(live)
