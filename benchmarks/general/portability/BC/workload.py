"""Select a five-minute rainfall observation for each station report."""

from random import Random


def compute(row):
    manual = row[6]
    if manual >= 0:
        return (manual + 50) // 100, 3, -1

    tips = row[3]
    gauge = row[5]
    if tips < 0:
        if gauge < 0:
            return -1, 0, -1
        return (gauge + 50) // 100, 2, -1

    scale = row[4]
    bucket = tips * scale
    if gauge < 0:
        check = -1
    elif abs(bucket - gauge) > scale:
        check = 1
    else:
        check = 0
    return (bucket + 50) // 100, 1, check


def special(rows, requests):
    """Inline the selection and avoid arithmetic on confirmed dry periods."""
    replies = []
    for _, _, _, count, scale, gauge, manual in rows:
        if manual >= 0:
            reply = ((manual + 50) // 100, 3, -1)
        elif count < 0:
            reply = (-1, 0, -1) if gauge < 0 else ((gauge + 50) // 100, 2, -1)
        elif count == 0 and gauge == 0:
            reply = (0, 1, 0)
        else:
            depth = count * scale
            flag = -1 if gauge < 0 else (1 if abs(depth - gauge) > scale else 0)
            reply = ((depth + 50) // 100, 1, flag)
        replies.append(reply)
    return tuple(replies)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def feed(live):
        deliveries = []
        for site in range(6):
            scale = 195 + draw(11)
            start = 10 + 3 * site + draw(8)
            stop = start + 14 + draw(10)
            delayed = start + 1 + draw(3)
            duplicate = start + 7 + draw(4)
            outage = 60 + draw(9)
            carry = draw(scale)
            for slot in range(72):
                if live:
                    rain = draw(3201)
                elif start <= slot < stop:
                    rain = 20 + draw(960)
                else:
                    rain = 0
                tips, carry = divmod(carry + rain, scale)
                gauge = max(0, rain + draw(61) - 30) if rain else 0
                if slot == duplicate:
                    tips += 3
                if slot == outage:
                    tips = gauge = -1
                elif slot in (start + 4, start + 5):
                    gauge = -1
                key = (site + 1, 5 * slot)
                count = -1 if slot == delayed else tips
                row = key + (0, count, scale, gauge, -1)
                deliveries.append((slot, row))
                if slot == delayed or slot == duplicate:
                    manual = rain if slot == duplicate else -1
                    revision = key + (1, tips, scale, gauge, manual)
                    deliveries.append((slot + 1 + draw(5), revision))

        # The archive groups by station and interval. The live feed merges
        # all stations by delivery time, including late revisions.
        if live:
            deliveries.sort(key=lambda item: item[0])
        return tuple(row for _, row in deliveries), ()

    return {"ordinary": feed(False), "adverse": feed(True)}
