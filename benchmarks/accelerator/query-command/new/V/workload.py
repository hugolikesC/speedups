"""Printing score packets for music stands at participating rehearsal sites."""


SOURCE = "sum(stand[1] * (score[0] * stand[2] + score[1] * stand[3] + score[3]) for stand in stands for score in scores if score[2] == stand[0])"


def direct(data):
    stands = data["stands"]
    scores = data["scores"]
    return sum(
        stand[1] * (score[0] * stand[2] + score[1] * stand[3] + score[3])
        for stand in stands for score in scores if score[2] == stand[0]
    )


def generate(seed, n):
    """Build equally sized tables of stand orders and scores in part packets."""
    state = seed % 4294967296

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) % 4294967296
        return (state * limit) >> 32

    packet_count = (n + 4) // 5

    def packet_ids(minimum):
        # Give each packet its minimum allocation before assigning extras.
        ids = [1 + i % packet_count for i in range(min(n, minimum * packet_count))]
        ids.extend(1 + draw(packet_count) for _ in range(n - len(ids)))
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            ids[i], ids[j] = ids[j], ids[i]
        return ids

    # Whole cents per printed side for black ink and colour at each site.
    rates = ((4, 18), (5, 24), (7, 28), (6, 21), (3, 15))
    stands = []
    for packet in packet_ids(1):
        black_rate, colour_rate = rates[draw(len(rates))]
        copies = 2 if draw(5) == 0 else 1
        stands.append((packet, copies, black_rate, colour_rate))

    scores = []
    for packet in packet_ids(2):
        black_sides = 1 + draw(6) + draw(9)
        colour_sides = 1 if draw(6) == 0 else 0
        binding = 15 if black_sides + colour_sides >= 8 else 0
        scores.append((black_sides, colour_sides, packet, binding))

    return {"stands": tuple(stands), "scores": tuple(scores)}
