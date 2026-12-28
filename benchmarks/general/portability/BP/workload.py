"""Choose cover frames for complete photo catalog status pages."""

from random import Random


def project(row):
    shoot, frame, flag, current, exported = row
    base = 5 * shoot
    if flag == 0:
        return base
    if flag == -1:
        return base + 1
    if exported == 0:
        return base + 2
    if exported < current:
        return base + 3
    return base + 4


def special(rows, requests):
    """Index the first cover in each status for the requested shoots."""
    shoots = {key // 5 for key in requests}
    first = {}
    remember = first.setdefault
    for index, row in enumerate(rows):
        shoot = row[0]
        if shoot not in shoots:
            continue
        flag = row[2]
        if flag == 1:
            exported = row[4]
            status = 2 if not exported else 3 if exported < row[3] else 4
        else:
            status = -flag
        remember(5 * shoot + status, index)
    return tuple(first.get(key, -1) for key in requests)


def _report(draw, count, pages):
    newest = 1000 + int(8000 * draw())
    photos = []
    for age in range(count):
        shoot = newest - age
        frames = 68 + int(25 * draw())
        for frame in range(1, frames + 1):
            # The newest import is waiting for its first review.
            flag, current, exported = 0, 1, 0
            if age:
                review = draw()
                if review < 0.35:
                    flag = -1
                elif review >= (0.61 if age <= 2 else 0.39):
                    flag = 1
                    current = 1 + int(7 * draw())
                    delivery = draw()
                    if delivery >= (0.50 if age <= 2 else 0.12):
                        exported = current
                        if current > 1 and draw() < 0.20:
                            exported -= 1
            photos.append((shoot, frame, flag, current, exported))
    requests = tuple(5 * (newest - age) + status
                     for age in range(pages) for status in range(5))
    return tuple(photos), requests


def cases(seed):
    draw = Random(seed).random
    shoots = 10 + int(4 * draw())
    ordinary = _report(draw, shoots, shoots)
    adverse = _report(draw, 19 + int(3 * draw()), 3)
    return {"ordinary": ordinary, "adverse": adverse}
