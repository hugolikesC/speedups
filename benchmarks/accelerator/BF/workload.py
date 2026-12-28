"""Show equipment availability for room and meeting-task previews."""

from operator import itemgetter
from random import Random


def label():
    return "Office meeting equipment availability"


def _pack(required, installed, loaners):
    """Interleave three raw inventory flags for each of the five device types."""
    item = 0
    for i in range(5):
        flags = ((required >> i) & 1) | (((installed >> i) & 1) << 1)
        flags |= ((loaners >> i) & 1) << 2
        item |= flags << (3 * i)
    return item


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def equipment():
        mask = 0
        for i, chance in enumerate((9, 6, 6, 5, 3)):
            if draw(10) < chance:
                mask |= 1 << i
        return mask

    # Four floors, eight rooms per floor, four possible time slots per room.
    rooms = [equipment() for _ in range(32)]
    desks = [draw(32) for _ in range(16)]
    profiles = (0b00001, 0b00111, 0b01001, 0b10111, 0b01111, 0b10001)
    ordinary = []
    for visit in range(10):
        if visit:
            # A loan starts or ends. Sometimes an installed device changes status.
            desks[draw(16)] ^= 1 << draw(5)
            if draw(3) == 0:
                rooms[draw(32)] ^= 1 << draw(5)
        choices = list(profiles)
        tasks = [choices.pop(draw(len(choices))) for _ in range(2 + draw(2))]
        tasks.append(tasks[0])
        for need in tasks:
            items = tuple(_pack(need, ready, desks[4 * (room // 8) + slot])
                          for room, ready in enumerate(rooms) for slot in range(4))
            ordinary.append(((), items))

    # Imported requests come from different offices and have custom equipment lists.
    adverse = []
    for _ in range(36):
        items = []
        for _ in range(32 + draw(9)):
            need = 1 + draw(31)
            stock = draw(32)
            for _ in range(3 + draw(3)):
                items.append(_pack(need, equipment(), stock))
        adverse.append(((), tuple(items)))
    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}


def score(item):
    """Negative missing count if impossible, otherwise number of loans required."""
    need = item & 0b001_001_001_001_001
    borrow = need & ~(item >> 1)
    missing = borrow & ~(item >> 2)
    return -missing.bit_count() if missing else borrow.bit_count()


def post(value):
    """0 unavailable, 1 multiple pickups, 2 one pickup, 3 ready in room."""
    if value < 0:
        return 0
    if value >= 2:
        return 1
    return 3 - value


def special(payload):
    """Construct the complete four-grade table by appending one device at a time."""
    _, frames = payload
    add_loan = bytes((0, 1, 1, 2)) + bytes(252)
    grades = bytes((3,))
    for _ in range(5):
        unavailable = bytes(len(grades))
        pickup = grades.translate(add_loan)
        # The next three bits are the high digit. Only 001 and 101 alter a grade.
        grades = b"".join((grades, unavailable, grades, grades,
                           grades, pickup, grades, grades))

    answers = []
    for _, items in frames:
        # Every frame has at least eight items, so itemgetter returns a tuple.
        try:
            answer = itemgetter(*items)(grades)
        except (IndexError, OverflowError):
            # The application ignores any higher bits of the supplied integers.
            answer = tuple(grades[item & 32767] for item in items)
        answers.append(answer)
    return tuple(answers)
