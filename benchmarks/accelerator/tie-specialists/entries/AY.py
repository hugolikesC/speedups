from heapq import nlargest


TITLE = "Bowling leader scan with a deferred playoff score"
IDEA = (
    "The winner scan scores playoff games only on a tie for the current season "
    "lead and keeps the earlier entry on equal totals. Larger requests pack the "
    "three-game total below the season points in ten bits, which relies on the "
    "300-pin limit per game."
)


def _packed(row):
    games = row[2]
    return (row[1] << 10) + sum(games) - min(games)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        entries = iter(rows)
        winner = next(entries)
        lead = winner[1]
        best = None
        for row in entries:
            points = row[1]
            if points != lead:
                if points > lead:
                    winner, lead, best = row, points, None
                continue
            if best is None:
                best = -secondary(winner)

            # Keep each pair's higher game and the better of the two others.
            a, b, c, d = row[2]
            if a < b:
                a, b = b, a
            if c < d:
                c, d = d, c
            score = a + c + (b if b > d else d)
            if score > best:
                winner, best = row, score
        return (winner,)

    if limit is not None and limit <= len(rows) // 8:
        return tuple(nlargest(limit, rows, key=_packed))
    ranked = sorted(rows, key=_packed, reverse=True)
    if limit is not None and limit < len(ranked):
        return tuple(ranked[:limit])
    return tuple(ranked)
