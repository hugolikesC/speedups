"""Estimate the second moment of table tennis equipment bills."""

SOURCE = "sum(visit[3] * bat[3] * pack[3] * board[3] * (visit[0] * visit[1] * bat[1] + visit[2] * pack[1] + visit[0] * visit[2] * board[1]) * (visit[0] * visit[1] * bat[1] + visit[2] * pack[1] + visit[0] * visit[2] * board[1]) for visit in bookings for bat in bats for pack in ballpacks for board in scoreboards)"


def direct(data):
    bookings = data["bookings"]
    bats = data["bats"]
    ballpacks = data["ballpacks"]
    scoreboards = data["scoreboards"]
    return sum(
        visit[3] * bat[3] * pack[3] * board[3]
        * (visit[0] * visit[1] * bat[1] + visit[2] * pack[1] + visit[0] * visit[2] * board[1])
        * (visit[0] * visit[1] * bat[1] + visit[2] * pack[1] + visit[0] * visit[2] * board[1])
        for visit in bookings
        for bat in bats
        for pack in ballpacks
        for board in scoreboards
    )


def generate(seed, n):
    """Create booking profiles and three independently selectable catalogues."""
    state = 1 + seed % 2_147_483_646

    def draw(limit):
        nonlocal state
        state = state * 16_807 % 2_147_483_647
        return state * limit // 2_147_483_647

    # Catalogue number, fee in cents, refundable deposit and selection count.
    bats = tuple((100 + j, 50 + 15 * j + 5 * draw(4), 500 + 250 * j, 1 + draw(80))
                 for j in range(min(12, n)))
    ballpacks = tuple((200 + j, 75 + 50 * j + 5 * draw(6), 0, 1 + draw(50))
                      for j in range(min(6, n)))
    # Option zero means keeping score without hired equipment.
    scoreboards = tuple((300 + j, 35 * j, 1000 * j, 1 + draw(40))
                        for j in range(min(4, n)))

    bookings = []
    for _ in range(n):
        tables = 1 + draw(6)
        doubles = draw(tables + 1)
        players = 2 * tables + 2 * doubles
        bookings.append((1 + draw(6), players, tables, 1 + draw(12)))
    return {"bookings": tuple(bookings), "bats": bats,
            "ballpacks": ballpacks, "scoreboards": scoreboards}
