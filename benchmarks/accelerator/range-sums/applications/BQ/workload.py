"""Count cells in review grids for adjacent textbook chapter ranges."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("chapter count outside the supported range")
    draw = Random(seed).getrandbits
    review_questions = 2 + draw(3)
    chapter_goals = 1 + draw(2)
    overview_questions = 1 + draw(2)
    shared_goals = 1 + draw(1)

    # Inclusive ranges [start, split] and [split + 1, end].
    bounds = ((n,), (0, 1), (1, 0, 1))
    end, split, start = ("var", 0), ("var", 1), ("var", 2)
    earlier = ("+", ("-", split, start), 1)
    later = ("-", end, split)
    questions = ("+", overview_questions, ("*", review_questions, earlier))
    goals = ("+", shared_goals, ("*", chapter_goals, later))
    return bounds, ("*", questions, goals)


def direct(bounds, expr):
    _, questions, goals = expr
    overview, per_chapter = questions[1], questions[2][1]
    shared, objectives = goals[1], goals[2][1]
    total = 0
    for end in range(bounds[0][0]):
        for split in range(end):
            columns = shared + objectives * (end - split)
            for start in range(split + 1):
                rows = overview + per_chapter * (split - start + 1)
                total += rows * columns
    return total
