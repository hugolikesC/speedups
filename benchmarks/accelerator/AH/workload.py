"""Freight platform offers from independent timetable snapshots."""

from random import Random


def label():
    return "Freight platform offers"


def _roll(rng, board, peak):
    occupied = 0
    for platform in (1, 2, 4):
        if (board >> 45) & platform:
            probability = 0.75 if peak else 0.68
        else:
            probability = 0.45 if peak else 0.30
        if rng.random() < probability:
            occupied |= platform
    return (board >> 3) | (occupied << 45)


def _amend(rng, board):
    start = int(rng.random() * 16)
    length = min(16 - start, 1 + int(rng.random() * 4))
    first = 1 << (3 * start + int(rng.random() * 3))
    mask = first * (((1 << (3 * length)) - 1) // 7)
    return board & ~mask if board & first else board | mask


def _request(rng):
    dwell = 1 + int(rng.random() * 5)
    ready = int(rng.random() * (17 - dwell))
    deadline = min(16, ready + dwell + int(rng.random() * 7))
    choices = (1, 2, 4, 3, 5, 6, 7, 7, 7, 7)
    return ready, dwell, deadline, choices[int(rng.random() * len(choices))]


def _encode(board, request):
    ready, dwell, deadline, eligible = request
    return (board | ((dwell - 1) << 48) | (ready << 52)
            | ((deadline - 1) << 56) | (eligible << 60))


def _stream(rng, rolling):
    terminals, proposals = 24, 8
    boards, requests = [], []
    for _ in range(terminals):
        board = 0
        for _ in range(16):
            board = _roll(rng, board, rolling)
        boards.append(board)
        for j in range(proposals):
            # Two services may be considering the same delivery window.
            if j and rng.random() < 0.12:
                requests.append(requests[-1])
            else:
                requests.append(_request(rng))

    frames = []
    for step in range(28):
        if step and rolling:
            for i, board in enumerate(boards):
                board = _roll(rng, board, True)
                boards[i] = _amend(rng, board) if rng.random() < 0.35 else board
            for i, (ready, dwell, end, allowed) in enumerate(requests):
                if ready == 0 or end == 1 or rng.random() < 0.12:
                    requests[i] = _request(rng)
                else:
                    # A delayed train may retain its previous relative arrival.
                    ready -= 0 if rng.random() < 0.20 else 1
                    requests[i] = ready, dwell, end - 1, allowed
        elif step and rng.random() < 0.875:
            for _ in range(int(rng.random() * 3)):
                i = int(rng.random() * terminals)
                boards[i] = _amend(rng, boards[i])
            for _ in range(1 + int(rng.random() * 5)):
                i = int(rng.random() * len(requests))
                ready, dwell, end, allowed = requests[i]
                if rng.random() < 0.25:
                    requests[i] = _request(rng)
                else:
                    delta = 1 if rng.random() < 0.65 else -1
                    requests[i] = min(15, max(0, ready + delta)), dwell, end, allowed

        items = tuple(_encode(boards[i // proposals], req) for i, req in enumerate(requests))
        frames.append(((), items))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}


def score(item):
    """Return four times the wait in slots plus the chosen platform, or zero."""
    dwell = 1 + ((item >> 48) & 15)
    first = (item >> 52) & 15
    end = 1 + ((item >> 56) & 15)
    allowed = (item >> 60) & 7
    if not allowed or first + dwell > end:
        return 0
    # A one every third bit covers the requested stay on platform one.
    stay = (((1 << (3 * dwell)) - 1) // 7) << (3 * first)
    for wait in range(end - first - dwell + 1):
        if allowed & 1 and not item & stay:
            return 4 * wait + 1
        if allowed & 2 and not item & (stay << 1):
            return 4 * wait + 2
        if allowed & 4 and not item & (stay << 2):
            return 4 * wait + 3
        stay <<= 3
    return 0


def post(value):
    """Keep the platform and round the wait up to half hours."""
    return 4 * (((value >> 2) + 1) // 2) + (value & 3)


class _Offers(dict):
    """Cache exact items, then relative availability for each stay length."""

    def __init__(self):
        super().__init__()
        self.windows = tuple(((1 << (3 * n)) - 1) // 7 for n in range(17))
        self.by_dwell = tuple({} for _ in range(16))

    def __missing__(self, item):
        answer = self.project(item)
        self[item] = answer
        return answer

    def project(self, item):
        """Look up the relative availability without retaining the raw item."""
        extra = (item >> 48) & 15
        first = (item >> 52) & 15
        width = 1 + ((item >> 56) & 15) - first
        allowed = (item >> 60) & 7
        if width <= extra or not allowed:
            answer = 0
        else:
            # Slot zero is now the requested arrival. Drop inaccessible space.
            free = ~(item >> (3 * first)) & (self.windows[width] * allowed)
            cache = self.by_dwell[extra]
            answer = cache.get(free)
            if answer is None:
                starts = free
                covered = 1
                while extra and starts:
                    step = covered if covered < extra else extra
                    starts &= starts >> (3 * step)
                    covered += step
                    extra -= step
                if starts:
                    first_bit = (starts & -starts).bit_length() - 1
                    wait, platform = divmod(first_bit, 3)
                    answer = 4 * ((wait + 1) // 2) + platform + 1
                else:
                    answer = 0
                cache[free] = answer
        return answer


def special(payload):
    _, frames = payload
    offers = _Offers()
    lookup = offers.__getitem__
    project = offers.project
    bypass = 0
    previous = None
    reply = ()
    output = []
    for _, items in frames:
        if items == previous:
            bypass = 0
        elif bypass:
            reply = tuple(map(project, items))
            bypass -= 1
        else:
            before = len(offers)
            reply = tuple(map(lookup, items))
            # After warm-up, probe the raw cache once every four changed
            # batches while most lookups miss. Projection remains active.
            if before and 2 * (len(offers) - before) > len(items):
                bypass = 3
        previous = items
        output.append(reply)
    return tuple(output)
