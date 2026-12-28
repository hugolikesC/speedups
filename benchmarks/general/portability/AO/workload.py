"""Place photographs in captioned frames for a printed catalog proof."""

from random import Random


def compute(row):
    pad = row[5]
    x = row[1] + pad
    y = row[2] + pad
    width = row[3] - 2 * pad
    height = row[4] - 2 * pad - row[6]
    iw, ih = row[7], row[8]
    if row[9]:
        iw, ih = ih, iw

    across = iw * height
    down = ih * width
    if row[10]:
        # Fill the opening. Round outward and pan along the cropped axis.
        if across > down:
            drawn = (across + ih - 1) // ih
            x -= (drawn - width) * row[11] // 1000
            width = drawn
        elif across < down:
            drawn = (down + iw - 1) // iw
            y -= (drawn - height) * row[12] // 1000
            height = drawn
    else:
        # Fit inside the opening. Center the unused space.
        if across > down:
            drawn = max(1, down // iw)
            y += (height - drawn) // 2
            height = drawn
        elif across < down:
            drawn = max(1, across // ih)
            x += (width - drawn) // 2
            width = drawn
    return row[0], x, y, width, height


def special(rows, requests):
    latest = {}
    answers = []
    for row in rows:
        frame = row[0]
        previous = latest.get(frame)
        if previous is not None and previous[0] == row:
            answer = previous[1]
        else:
            answer = compute(row)
            latest[frame] = (row, answer)
        answers.append(answer)
    return tuple(answers)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Forty A4 pages. Locations are local to the page, in tenths of a mm.
    book = []
    for frame in range(240):
        slot = frame % 6
        left = 160 + 930 * (slot % 2)
        top = 200 + 850 * (slot // 2)
        book.append([frame, left, top, 850, 760, 10 + 5 * pick(5), 60 * pick(3),
                     1600 + pick(4001), 1600 + pick(4001), pick(2), pick(2),
                     pick(1001), pick(1001)])

    proof = tuple(map(tuple, book))
    active = 6 * pick(40)
    page = book[active:active + 6]
    edits = list(proof)
    for _ in range(80):
        picture = page[pick(6)]
        action = pick(6)
        if action == 0:
            picture[9] ^= 1
        elif action == 1:
            picture[10] ^= 1
        elif action == 2:
            picture[6] = (picture[6] + 60) % 180
        elif action == 3:
            picture[5] = 10 if picture[5] == 30 else picture[5] + 5
        else:
            picture[10] = 1
            picture[11] = pick(1001)
            picture[12] = pick(1001)
        edits.extend(map(tuple, page))

    # A separate design review starts at the original proof. Compare
    # a wider inset and an alternative three-column page throughout.
    revisions = list(proof)
    for row in proof:
        revisions.append(row[:5] + (row[5] + 15,) + row[6:])
    for row in proof:
        slot = row[0] % 6
        left = 120 + 635 * (slot % 3)
        top = 190 + 1320 * (slot // 3)
        revisions.append((row[0], left, top, 590, 1265) + row[5:])

    return {"ordinary": (tuple(edits), ()), "adverse": (tuple(revisions), ())}
