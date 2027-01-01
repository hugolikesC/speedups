"""How far does an image carousel drift from a five-second slide timer?

A display plays optional welcome images once, then repeats a sequence of
photo albums. Each album has a longer caption card and shorter photos.
The seed changes the welcome sequence, album lengths, holds and media IDs.
The answer after n slides is in milliseconds, positive for a late finish.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    holds = [500 * rng.randint(8, 14) for _ in range(rng.randrange(6))]
    repeat_from = len(holds)
    for _ in range(rng.randint(1, 12)):
        holds.append(500 * rng.randint(13, 18))
        holds.extend(500 * rng.randint(6, 9) for _ in range(rng.randint(1, 8)))

    # The playback sequence is independent of the library's media IDs.
    order = list(range(len(holds)))
    rng.shuffle(order)
    following = order[1:] + [order[repeat_from]]
    next_slide = [0] * len(order)
    offset_ms = [0] * len(order)
    for slide, successor, duration in zip(order, following, holds):
        next_slide[slide] = successor
        offset_ms[slide] = duration - 5000
    return n, order[0], next_slide, offset_ms


def total(n, first_slide, next_slide, offset_ms):
    drift = 0
    slide = first_slide
    for i in range(n):
        slide, drift = next_slide[slide], drift + offset_ms[slide]
    return drift


def check(n, first_slide, next_slide, offset_ms):
    """Double the playback block length and combine the blocks selected by n."""
    after = next_slide
    change = offset_ms
    current = first_slide
    answer = 0
    while n:
        if n % 2:
            answer += change[current]
            current = after[current]
        n //= 2
        if n:
            change = [delta + change[end] for delta, end in zip(change, after)]
            after = [after[end] for end in after]
    return answer
