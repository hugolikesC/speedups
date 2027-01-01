"""Find which daily passenger timetables mention each platform under review.

Each file is a fixed-size extract for one fictional line and service day.
An identifier combines the line, stop number and platform number. Inspectors
check two opening calls on the first line and two freight-only platforms at
its first junction, then sample other identifiers from the network register.
"""

from random import Random


LINES = "ABCDEFGHJKLMNPQR"
STOPS = 24


def _platform(line, stop, number):
    return f"{line}{stop:02d}-P{number:02d}".encode()


def _clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _timetable(rng, line, day, length):
    page = bytearray(f"Passenger timetable | Line {line} | Day {day}\n".encode())
    page.extend(b"Train  Arr    Dep    Platform  To\n")
    opening = rng.randint(270, 300)
    for run in range(84):
        reverse = (day - 1 + run) % 2
        terminal = 1 if reverse else STOPS
        minute = opening + 12 * run
        for hop in range(STOPS):
            stop = STOPS - hop if reverse else hop + 1
            number = 1 + reverse
            # Every fourth stop is a junction with two relief platforms.
            if stop % 4 == 0 and rng.randrange(5) == 0:
                number += 2
            arrival = _clock(minute) if hop else "--:--"
            departure = _clock(minute + 1) if stop != terminal else "--:--"
            fields = f"{line}{run+1:03d}   {arrival}  {departure}  ".encode()
            fields += _platform(line, stop, number) + f"   {line}{terminal:02d}\n".encode()
            if len(page) + len(fields) > length:
                return bytes(page[:length]).ljust(length)
            page.extend(fields)
            minute += rng.randint(3, 5)
    return bytes(page[:length]).ljust(length)


def generate(seed, count, length, terms):
    rng = Random(seed)
    lines = list(LINES)
    rng.shuffle(lines)
    files = tuple(
        _timetable(rng, lines[i % len(lines)], 1 + i // len(lines), length)
        for i in range(count)
    )
    # Junction platforms 5 and 6 serve freight only.
    priority = [_platform(lines[0], stop, number)
                for stop, number in ((1, 1), (2, 1), (4, 5), (4, 6))]
    register = [
        _platform(line, stop, number)
        for line in lines
        for stop in range(1, STOPS + 1)
        for number in range(1, 7 if stop % 4 == 0 else 3)
    ]
    pool = [code for code in register if code not in priority]
    words = priority + rng.sample(pool, terms - len(priority))
    rng.shuffle(words)
    return files, tuple(words)
