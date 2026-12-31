"""Count individual cart moves and pairs of moves on the same trip."""


def solve(params):
    n = params["n"]
    if n < 2:
        return 0
    drag = params["drag"]
    # Choose one or two crossed grid intervals and the destination
    # coordinate beyond them, all on a single axis.
    one = n * (n - 1) // 2
    two = one * (n - 2) // 3
    # Each pair occurs along one axis or uses one move on each axis.
    pairs = 2 * n * two + one * one
    first_cost = 2 * params["rolling"] + drag
    return 2 * params["half_pitch"] * (n * one * first_cost + pairs * drag)
