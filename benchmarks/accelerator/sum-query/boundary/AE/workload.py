"""Aggregate conversion costs for workshop shelf label proposals."""


SOURCE = "sum(shelf[3] + label[3] + shelf[1] * label[1] + shelf[2] * label[2] for shelf in shelves for label in labels if shelf[0] != label[0])"


def generate(seed, n):
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % limit

    # The sample covers the three core systems first. Standard rails
    # dominate installed shelves more strongly than the offer catalog.
    installed = (0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 3)
    offered = (0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 3)
    shelves = []
    labels = []
    for i in range(n):
        old = i if i < 3 else installed[draw(len(installed))]
        slots = 5 + draw(20)
        wide = draw(slots // 2 + 1)
        removal = 60 + 8 * slots + 25 * old + draw(30)
        shelves.append((old, slots - wide, wide, removal))

        new = i if i < 3 else offered[draw(len(offered))]
        narrow_clip = 5 + 3 * new + draw(9)
        wide_clip = narrow_clip + 3 + draw(6)
        rail = 30 + 10 * new + draw(30)
        labels.append((new, narrow_clip, wide_clip, rail))

    for rows in (shelves, labels):
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
    return {"shelves": tuple(shelves), "labels": tuple(labels)}


def direct(data):
    shelves = data["shelves"]
    labels = data["labels"]
    return sum(shelf[3] + label[3] + shelf[1] * label[1] + shelf[2] * label[2]
               for shelf in shelves for label in labels if shelf[0] != label[0])
