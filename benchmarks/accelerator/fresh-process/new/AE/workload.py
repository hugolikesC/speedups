"""Literal copy checks on a food hall's menu print file."""

from random import Random


_COUNTERS = (
    (b"soup counter",
     (b"tomato soup", b"leek and potato soup", b"onion soup",
      b"lentil soup", b"corn chowder", b"roast pumpkin soup"),
     (b"herb toast", b"basil oil", b"croutons", b"chilli oil")),
    (b"flatbread oven",
     (b"roast pepper flatbread", b"olive flatbread", b"mushroom flatbread",
      b"onion flatbread", b"potato flatbread", b"garlic flatbread"),
     (b"rocket", b"feta", b"chilli oil", b"fresh basil")),
    (b"ice cream cart",
     (b"vanilla ice cream", b"lemon sorbet", b"chocolate ice cream",
      b"mint ice cream", b"peach sorbet", b"mango sorbet"),
     (b"caramel", b"wafer", b"coconut flakes", b"chocolate chips")),
    (b"tea bar",
     (b"mint tea", b"peach tea", b"lemon tea",
      b"jasmine tea", b"ginger tea", b"iced black tea"),
     (b"honey", b"lemon slice", b"fresh mint", b"vanilla syrup")),
)


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected positive file size and nonnegative query count")
    rng = Random(seed)
    text = bytearray()
    starts = []
    cards = []
    while len(text) < n:
        counter = rng.choice(_COUNTERS)
        title, dishes, extras = counter
        starts.append(len(text))
        cards.append(counter)
        text.extend(title + b"\n")
        for dish in rng.sample(dishes, rng.randint(3, len(dishes))):
            text.extend(dish + b" + " + rng.choice(extras) + b"\n")
        text.extend(b"\n")
    starts.append(n)

    requests = []
    for _ in range(q):
        i = rng.randrange(len(cards))
        title, dishes, extras = cards[i]
        scope = rng.randrange(8)
        if scope < 4:
            left, right = starts[i], starts[i + 1]
        elif scope < 7:
            left = starts[i]
            right = starts[min(i + rng.randint(2, 5), len(cards))]
        else:
            left, right = 0, n

        field = rng.randrange(8)
        if field < 3:
            word = rng.choice(dishes)
        elif field < 5:
            word = rng.choice(extras)
        elif field < 7:
            word = rng.choice(rng.choice(dishes).split())
        else:
            word = rng.choice((title, b"\n", b" + "))
        requests.append((left, right, word))

    return bytes(text[:n]), tuple(requests)
