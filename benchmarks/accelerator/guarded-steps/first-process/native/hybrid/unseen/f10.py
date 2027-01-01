"""How often does the lead switch as park visitors choose between two picnic locations?"""


def initial(seed):
    return seed + 1, 0, 0, 0, 0, 0


def step(stream, margin, leader, switches, ties, widest):
    stream = 69621 * stream % 2147483647
    margin += 1 if stream % 2 else -1
    if margin == 0:
        ties += 1
    else:
        side = 1 if margin > 0 else -1
        if leader != 0 and leader != side:
            switches += 1
        leader = side
        if side * margin > widest:
            widest = side * margin
    return stream, margin, leader, switches, ties, widest


def control(state, ticks):
    stream, margin, leader, switches, ties, widest = state
    for _ in range(ticks):
        stream = 69621 * stream % 2147483647
        vote = 1 if stream % 2 else -1
        # With unit votes only the first vote after a tie can change leaders.
        if margin == 0:
            if vote == -leader:
                switches += 1
            leader = vote
        margin += vote
        if not margin:
            ties += 1
        elif abs(margin) > widest:
            widest = abs(margin)
    return stream, margin, leader, switches, ties, widest
