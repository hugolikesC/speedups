"""Find the last numbered seat in a circular every-kth-seat prize draw."""


def solve(seed, n):
    stride = 2 + seed % 23
    winner = 0
    for i in range(n):
        winner = (winner + stride) % (i + 1)
    return winner + 1 if n > 0 else 0


def control(seed, n):
    if not n:
        return 0
    k = 2 + seed % 23
    # Remove a complete sweep of seats in each round, then undo the renumbering.
    rounds = []
    size = n
    while size >= k:
        rounds.append(size)
        size -= size // k
    seat = 0
    for count in range(2, size + 1):
        seat = (seat + k) % count
    for count in reversed(rounds):
        seat -= count % k
        if seat < 0:
            seat += count
        else:
            seat += seat // (k - 1)
    return seat + 1
