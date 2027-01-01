"""Search a print shop's job queues for short task labels.

Each JSON page covers one production line. A few operations dominate
its queue. Dispatchers look for complete quoted labels, drawing most
from recorded jobs and the rest from lines idle during this shift.
"""

from random import Random


TASKS = (
    b"pick", b"cut", b"print", b"dry", b"fold", b"trim", b"glue", b"bind",
    b"check", b"count", b"tag", b"wrap", b"box", b"sort", b"stack", b"load",
)
STATES = (b"new", b"ready", b"ready", b"busy", b"hold")


def generate(seed, count, length, terms):
    rng = Random(seed)
    lines = list(b"ABCDEFGHJKLMNPQRSTUVWXYZ23456789")
    rng.shuffle(lines)
    running, idle = lines[:16], lines[16:]
    job_id = rng.randrange(100000, 800000)
    files = []
    labels = {}

    for page in range(count):
        line = running[page % len(running)]
        tasks = [b'"%s-%c"' % (task, line) for task in TASKS]
        rng.shuffle(tasks)
        data = bytearray(b'{"page":%d,"jobs":[' % (page + 1))
        # Mix the line's regular backlog with batches of its three
        # busiest operations. Leave room for the closing brackets.
        for i in range(length // 32):
            if i % 2:
                label = tasks[rng.randrange(3)]
            else:
                label = tasks[(i // 2) % len(tasks)]
            record = b'{"id":%d,"task":%s,"qty":%d,"state":"%s"}' % (
                job_id, label, rng.randint(1, 500), rng.choice(STATES)
            )
            separator = b"," if i else b""
            if len(data) + len(separator) + len(record) + 2 > length:
                break
            data.extend(separator)
            data.extend(record)
            labels[label] = None
            job_id += 1
        data.extend(b"]}")
        # Pages occupy fixed slots. Trailing spaces are JSON whitespace.
        files.append(bytes(data).ljust(length))

    inactive = [b'"%s-%c"' % (task, line) for line in idle for task in TASKS]
    misses = max(2, terms // 4, terms - len(labels))
    words = rng.sample(list(labels), terms - misses)
    words.extend(rng.sample(inactive, misses))
    rng.shuffle(words)
    return tuple(files), tuple(words)
