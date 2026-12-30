from collections import defaultdict


TITLE = "Stable tank groups with shared playback decoding"
IDEA = (
    "Group cards by tank and sort only the groups needed for the prefix, "
    "sharing each decoded rotation slot across cards with identical JSON text. "
    "When every card has different playback text, the lookup table saves no decoding."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()

    by_tank = defaultdict(list)
    for row in rows:
        by_tank[row[0]].append(row)
    if not by_tank:
        return ()

    slots = {}

    def slot(row):
        text = row[2]
        value = slots.get(text)
        if value is None:
            value = slots[text] = secondary(row)
        return value

    if limit == 1:
        cards = by_tank[min(by_tank)]
        if len(cards) == 1:
            return (cards[0],)
        return (min(cards, key=slot),)

    ordered = []
    for tank in sorted(by_tank):
        cards = by_tank.pop(tank)
        if len(cards) > 1:
            cards.sort(key=slot)
        if limit is not None and len(ordered) + len(cards) >= limit:
            ordered.extend(cards[:limit - len(ordered)])
            break
        ordered.extend(cards)
    return tuple(ordered)
