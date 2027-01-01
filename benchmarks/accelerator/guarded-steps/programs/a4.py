"""How many blanks does a press finish or reject when its waiting buffer is finite?"""


def initial(seed):
    return seed + 1, 1 + seed % 5, 0, 0, 2 + seed % 7, 0, 0


def step(stream, arrival, busy, waiting, capacity, finished, rejected):
    arrival -= 1
    if busy > 0:
        busy -= 1
        if busy == 0:
            finished += 1
    # Incoming blanks enter the buffer before this tick's dispatch.
    if arrival == 0:
        if waiting == capacity:
            rejected += 1
        else:
            waiting += 1
        stream = stream * 48271 % 2147483647
        arrival = 5 + stream % 17
    if busy == 0 and waiting > 0:
        waiting -= 1
        stream = stream * 48271 % 2147483647
        busy = 8 + stream % 11
    return stream, arrival, busy, waiting, capacity, finished, rejected


def control(state, ticks):
    stream, arrival, busy, waiting, capacity, finished, rejected = state
    while ticks:
        # Advance directly to the next arrival or completion.
        span = busy if 0 < busy < arrival else arrival
        if span > ticks:
            span = ticks
        ticks -= span
        arrival -= span
        if busy:
            busy -= span
            if not busy:
                finished += 1
        if not arrival:
            if waiting < capacity:
                waiting += 1
            else:
                rejected += 1
            stream = stream * 48271 % 2147483647
            arrival = 5 + stream % 17
        if not busy and waiting:
            waiting -= 1
            stream = stream * 48271 % 2147483647
            busy = 8 + stream % 11
    return stream, arrival, busy, waiting, capacity, finished, rejected
