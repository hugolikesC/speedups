"""Find the current revision of a warehouse transfer from its printed ticket."""

from random import Random


def project(row):
    return row[1] * 100_000 + row[2]


def special(rows, requests):
    # Ticket serials are local to the issuing warehouse. Split each request
    # once and index the original serials without constructing combined keys.
    sites = [{} for _ in range(100)]
    for i, row in enumerate(rows):
        sites[row[1]].setdefault(row[2], i)

    result = []
    for ticket in requests:
        site, serial = divmod(ticket, 100_000)
        result.append(sites[site].get(serial, -1) if 1 <= site <= 99 else -1)
    return tuple(result)


def cases(seed):
    random = Random(seed)

    def draw(n):
        return int(random.random() * n)

    def journal(audit):
        # One shift at twelve sites. Each keeps its own serial counter.
        first = 5_000 + draw(60_000)
        next_serial = [first] * 13
        history = []
        current = []

        def revise(i):
            _, src, serial, dst, cartons, priority, mode = current[i]
            if draw(2):
                priority = (priority + 1 + draw(2)) % 3
                if priority == 2:
                    mode = 1 + draw(2)
            else:
                mode = (mode + 1 + draw(2)) % 3
            row = (len(history) + 1, src, serial, dst, cartons, priority, mode)
            history.append(row)
            current[i] = row

        count = (800 if audit else 600) + draw(101)
        for i in range(count):
            src = 1 + draw(12)
            dst = 1 + (src + draw(11)) % 12
            serial = next_serial[src]
            next_serial[src] += 1
            priority = draw(3) if draw(4) == 0 else 0
            mode = 1 + draw(2) if priority == 2 else draw(3)
            row = (len(history) + 1, src, serial, dst, 1 + draw(60), priority, mode)
            current.append(row)
            history.append(row)
            if not audit and (i == 0 or draw(3) == 0):
                revise(draw(i + 1))

        if audit:
            # The first wave has departed. Later bookings keep changing.
            for _ in range(350 + draw(151)):
                revise(count // 2 + draw(count - count // 2))

        requests = []
        scans = 72 + draw(13) if audit else 48 + draw(17)
        for j in range(scans):
            if j == 0 or (j > 1 and draw(4 if audit else 16) == 0):
                # A ticket issued before the retained shift.
                src, serial = 1 + draw(12), first - 1 - draw(80)
            else:
                i = draw(count // 4) if audit else draw(count)
                src, serial = current[i][1:3]
            requests.append(src * 100_000 + serial)
        return tuple(reversed(history)), tuple(requests)

    return {"ordinary": journal(False), "adverse": journal(True)}
