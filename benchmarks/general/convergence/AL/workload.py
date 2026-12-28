"""Replay a karting scoreboard's two least significant lap digits."""

from random import Random


def cases(seed):
    draw = Random(seed).random
    table = tuple(bytes((s + step) % 100 for s in range(100))
                  for step in (1, -1))
    histories = []
    # Four endurance races with twenty karts each. Karts in a race share
    # a nominal event volume but differ in pace and time off the circuit.
    for _ in range(4):
        volume = 650 + int(draw() * 201)
        for _ in range(20):
            initial = int(draw() * 100)
            length = volume - int(draw() * 141)
            events = bytes(1 if draw() < 0.004 else 0 for _ in range(length))
            histories.append((initial, events))
    return {"Endurance karting scoreboard": (table, tuple(histories))}


def special(label, table, histories):
    """For this table, each deduction replaces a presumed +1 with a -1."""
    return tuple((start + len(events) - 2 * events.count(b"\x01")) % 100
                 for start, events in histories)
