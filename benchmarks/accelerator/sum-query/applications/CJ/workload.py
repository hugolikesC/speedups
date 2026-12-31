"""Screen time requested by looping book fair displays."""

SOURCE = "sum((title[1] + card[2] - run[2]) * wall[2] * run[1] for title in titles for card in cards if card[0] == title[0] for wall in walls if wall[1] >= card[1] for run in runs if run[0] == wall[0])"


def direct(data):
    titles = data["titles"]
    cards = data["cards"]
    walls = data["walls"]
    runs = data["runs"]
    return sum(
        (title[1] + card[2] - run[2]) * wall[2] * run[1]
        for title in titles
        for card in cards if card[0] == title[0]
        for wall in walls if wall[1] >= card[1]
        for run in runs if run[0] == wall[0]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 cards")

    # Fixed integer arithmetic gives the same choices on every Python version.
    state = (seed ^ 0xA72193DB) & 0xFFFFFFFF

    def pick(count):
        nonlocal state
        state = (22695477 * state + 1) & 0xFFFFFFFF
        return (state * count) >> 32

    title_count = (n + 1) // 2
    titles = []
    for number in range(title_count):
        words = 1 + pick(10)
        byline = 2 + pick(5)
        dwell = 3 + (words + byline + 2) // 3
        titles.append((number, dwell, words, byline))

    # A cover for each title, followed by a second set with review extracts.
    cards = []
    for number in range(n):
        words = 0 if number < title_count else 6 + pick(25)
        height = 720
        if words:
            height = 1080 if words <= 18 else 1440
        cards.append((number % title_count, height, (words + 2) // 3, words))

    wall_count = (n + 2) // 3
    zones = (wall_count + 2) // 3
    walls = []
    for number in range(wall_count):
        height = (720, 1080, 1080, 1440, 2160)[pick(5)]
        walls.append((number % zones, height, 1 + pick(4), number))

    runs = tuple((block % zones, 1 + pick(4), pick(3), block)
                 for block in range((n + 1) // 2))
    return {"titles": tuple(titles), "cards": tuple(cards),
            "walls": tuple(walls), "runs": runs}
