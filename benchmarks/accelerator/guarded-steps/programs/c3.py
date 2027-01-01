"""What score does a series of best-of-five table tennis matches reach after a given number of rallies?"""


def initial(seed):
    return 0, 0, 0, 0, 0, 0, seed % 2, seed % 9 - 4, seed + 37


def step(a, b, games_a, games_b, wins_a, wins_b, opener, edge, draw):
    total = a + b
    turns = total // 2 if total < 20 else total
    server = (opener + turns) % 2
    chance = 54 + edge if server == 0 else 46 + edge
    draw = (1664525 * draw + 1013904223) % 4294967296
    if draw // 65536 % 100 < chance:
        a += 1
    else:
        b += 1
    if (a >= 11 and a >= b + 2) or (b >= 11 and b >= a + 2):
        if a > b:
            games_a += 1
        else:
            games_b += 1
        a = 0
        b = 0
        opener = 1 - opener
        if games_a == 3 or games_b == 3:
            if games_a == 3:
                wins_a += 1
            else:
                wins_b += 1
            games_a = 0
            games_b = 0
    return a, b, games_a, games_b, wins_a, wins_b, opener, edge, draw


def control(state, ticks):
    a, b, ga, gb, wa, wb, opener, edge, draw = state
    on_serve = 54 + edge
    receiving = 46 + edge
    for _ in range(ticks):
        total = a + b
        turn = total % 4 // 2 if total < 20 else total % 2
        draw = (1664525 * draw + 1013904223) % 4294967296
        if draw // 65536 % 100 < (on_serve if turn == opener else receiving):
            a += 1
            if a < 11 or a - b < 2:
                continue
            ga += 1
        else:
            b += 1
            if b < 11 or b - a < 2:
                continue
            gb += 1
        opener = 1 - opener
        a = b = 0
        if ga == 3:
            wa += 1
            ga = gb = 0
        elif gb == 3:
            wb += 1
            ga = gb = 0
    return a, b, ga, gb, wa, wb, opener, edge, draw
