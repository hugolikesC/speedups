"""How much cable winds onto a reel as the circumference grows with each completed layer?"""


def initial(seed):
    capacity = 64 + seed % 189
    turn = seed // 19 % capacity
    circumference = 300 + seed // 7 % 1201
    growth = 6 + seed // 13 % 39
    return turn, capacity, circumference, growth, 0, 0


def step(turn, capacity, circumference, growth, layers, length):
    length += circumference
    turn += 1
    if turn == capacity:
        turn = 0
        circumference += growth
        layers += 1
    return turn, capacity, circumference, growth, layers, length


def control(state, ticks):
    turn, capacity, circumference, growth, layers, length = state
    full, tail = divmod(turn + ticks, capacity)
    # Each layer adds a constant length to every subsequent turn.
    extra = capacity * full * (full - 1) // 2 + full * tail
    length += circumference * ticks + growth * extra
    return tail, capacity, circumference + full * growth, growth, layers + full, length
