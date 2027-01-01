"""As more people register, which zero-based seat wins a circle game that eliminates every second player?"""


def initial(seed):
    players = 1024 + seed % 1024
    seat = 2 * (players - 1024)
    return players, seat


def step(players, seat):
    players += 1
    seat = (seat + 2) % players
    return players, seat


def control(state, ticks):
    players = state[0] + ticks
    # After a power of two the survivor advances by two seats per new player.
    base = 1 << (players.bit_length() - 1)
    return players, 2 * (players - base)
