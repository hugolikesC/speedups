"""Estimate staff time for a museum's cabinet inventory programme."""

SOURCE = "sum(cabinet[0] * visit[1] + (cabinet[2] - cabinet[3]) * visit[2] + cabinet[3] * visit[3] for cabinet in cabinets for visit in visits if visit[0] == cabinet[1])"


def direct(data):
    cabinets = data["cabinets"]
    visits = data["visits"]
    return sum(
        cabinet[0] * visit[1] + (cabinet[2] - cabinet[3]) * visit[2] + cabinet[3] * visit[3]
        for cabinet in cabinets
        for visit in visits if visit[0] == cabinet[1]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rows")
    state = seed & 0xffffffff

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    zones = min(n, max(2, (n + 3) // 4))
    rotating = (zones + 3) // 4
    cabinets = []
    visits = []
    for i in range(n):
        # Every zone has a cabinet and an annual audit. The rotating
        # exhibitions receive extra cabinets and additional spot checks.
        if i < zones:
            room = destination = i
        elif i < zones + rotating:
            room = destination = i - zones
        else:
            room = draw(zones)
            destination = draw(rotating)

        drawers = 2 + draw(11)
        assigned = drawers * (1 + draw(7)) + draw(drawers)
        loaned = draw(1 + assigned // 4) if draw(3) == 0 else 0
        cabinets.append((drawers, room, assigned, loaned))

        # Annual audits include a closer examination of the label.
        handling = 6 + draw(10)
        inspection = (17 if i < zones else 4) + draw(8)
        paperwork = 25 + draw(36)
        visits.append((destination, handling, inspection, paperwork))

    return {"cabinets": shuffled(cabinets), "visits": shuffled(visits)}
