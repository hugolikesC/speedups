"""True suggests reuse when most samples keep the first queued job and average
under half an edited row per job, assuming uniform use of two proofs and one
order. False suggests less reuse. One shared cover can skew the estimate."""


def group(payload):
    (proofs, orders, _), frames = payload
    n = len(frames)
    if n < 2:
        return False
    p, o = len(proofs), len(orders)
    votes = 0
    for i in (1, n // 2, n - 1):
        proof_edits, order_edits, queue = frames[i]
        exposure = 2 * len(proof_edits) * o + len(order_edits) * p
        if 2 * exposure < p * o and queue[0] == frames[i - 1][2][0]:
            votes += 1
    return votes >= 2
