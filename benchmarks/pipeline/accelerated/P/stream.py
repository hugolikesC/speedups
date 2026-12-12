"""Two views of a live 100-question quiz, with complete compact JSON replies."""
from json.encoder import encode_basestring_ascii as quote
from operator import itemgetter
from random import Random


class _Tokens(dict):
    """Memoize scalar JSON by value. Discard the table at a fixed size."""

    def __init__(self, width):
        super().__init__({i: str(i) for i in range(101)})
        self[None] = "null"
        self.limit = len(self) + 2 * width

    def __missing__(self, value):
        if len(self) >= self.limit:
            self.clear()
        if type(value) is str:
            text = quote(value)
        else:
            text = "null" if value is None else str(value)
        self[value] = text
        return text


def _render(parts, values, tokens):
    # itemgetter uses the scalar values as dictionary keys, in order.
    if len(values) == 1:
        parts[1] = tokens[values[0]]
    else:
        parts[1::2] = itemgetter(*values)(tokens)
    return "".join(parts).encode("ascii")


class _Writer:
    def __init__(self, names, block=0):
        size = len(names)
        order = sorted(range(size), key=names.__getitem__)
        self.permute = None if order == list(range(size)) else itemgetter(*order)
        self.tokens = _Tokens(size)
        self.previous = self.last = None
        # The first prefix opens the array. Each later prefix closes the
        # preceding pair, even if it belongs to a different block.
        parts = []
        for index in order:
            prefix = "],[" if parts else "[["
            parts.extend((prefix + quote(names[index]) + ",", ""))
        if not block:
            parts.append("]]\n")
            self.parts = parts
            self.blocks = None
        else:
            self.blocks = [(slice(i, i + block), parts[2 * i:2 * (i + block)])
                           for i in range(0, size, block)]
            self.blocks[-1][1].append("]]\n")
            self.saved = [None] * len(self.blocks)
            self.chunks = [b""] * len(self.blocks)

    def encode(self, values):
        if values == self.previous:
            return self.last
        ordered = values if self.permute is None else self.permute(values)
        if self.blocks is None:
            reply = _render(self.parts, ordered, self.tokens)
        else:
            for i, (interval, parts) in enumerate(self.blocks):
                current = ordered[interval]
                if current != self.saved[i]:
                    self.chunks[i] = _render(parts, current, self.tokens)
                    self.saved[i] = current
            reply = b"".join(self.chunks)
        self.previous, self.last = values, reply
        return reply


def _ranked_writer(names):
    return _Writer(names)


def _seat_writer(names):
    return _Writer(names, block=16)


def _picker(seed):
    rng = Random(seed)

    def pick(low, high):
        return low + int(rng.random() * (high - low + 1))

    return pick


def _roster(size, pick):
    colors = ("Blue", "Gold", "Lime", "Mint", "Opal", "Ruby", "Rosé", "Indigo",
              "Silver", "Crème", "Cobalt", "Violet", "Grün", "赤", "Teal", "Coral")
    animals = ("Fox", "Puma", "Otter", "Owl", "Lynx", "Kestrel", "Bear", "Panda",
               "Ray", "Salamander", "Gecko", "Wren", "Ibis", "Kiwi", "Seal", "Koala")
    return [f"{colors[pick(0, len(colors) - 1)]} {animals[pick(0, len(animals) - 1)]} {i + 1:03d}"
            for i in range(size)]


def _labels(size):
    return tuple(f"{field}/{i + 1:03d}" for field in ("name", "place", "score") for i in range(size))


def _snapshot(players, scores, eligible, ranked):
    # Stable seat order breaks display ties. Equal scores share a place.
    seats = range(len(players))
    leaders = sorted((i for i in seats if eligible[i]), key=scores.__getitem__, reverse=True)
    places = [None] * len(players)
    for position, i in enumerate(leaders):
        if position == 0 or scores[i] != scores[leaders[position - 1]]:
            place = position + 1
        places[i] = place
    order = leaders + [i for i in seats if not eligible[i]] if ranked else seats
    return tuple(column[i] for column in (players, places, scores) for i in order)


def _rounds(pick):
    # A public leaderboard is republished after every synchronized round.
    size = 96
    players = _roster(size, pick)
    strength = [pick(45, 88) for _ in players]
    joined = [1 if pick(0, 9) else pick(2, 5) for _ in players]
    scores = [0] * size
    frames = []
    for number in range(101):
        eligible = [start <= number for start in joined]
        if number:
            difficulty = pick(-18, 20)
            for i in range(size):
                if eligible[i] and pick(1, 100) <= strength[i] - difficulty:
                    scores[i] += 1
        frames.append(_snapshot(players, scores, eligible, True))
    return _labels(size), frames, _ranked_writer


def _submissions(pick):
    # A proctor sees stable seats during an independently paced quiz.
    size = 64
    players = _roster(size, pick)
    strength = [pick(50, 90) for _ in players]
    attempts = [pick(35, 65) if i < size - 3 else 0 for i in range(size)]
    scores = [sum(pick(1, 100) <= strength[i] for _ in range(attempts[i])) for i in range(size)]
    eligible = [n > 0 for n in attempts]
    frames = [_snapshot(players, scores, eligible, False)]
    held = pick(0, size - 4)
    for event in range(1, 141):
        if event in (35, 85):
            eligible[held] = event == 85  # Review hold, then reinstatement.
        elif event in (45, 110):
            i = pick(0, size - 1)
            players[i] = players[i].replace(" ", "-", 1)
        elif event in (60, 120):
            i = pick(0, size - 4)
            scores[i] = max(0, scores[i] - 1)  # Marking correction.
        else:
            i = pick(0, size - 1)
            while attempts[i] == 100 or (i == held and not eligible[i]):
                i = (i + 1) % size
            eligible[i] = True
            attempts[i] += 1
            if pick(1, 100) <= strength[i]:
                scores[i] += 1
        frames.append(_snapshot(players, scores, eligible, False))
    return _labels(size), frames, _seat_writer


def cases(seed: int) -> dict[str, tuple]:
    return {"quiz-ranked-board": _rounds(_picker(2 * seed)),
            "quiz-seat-updates": _submissions(_picker(2 * seed + 1))}
