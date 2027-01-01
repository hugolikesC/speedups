"""Track losses, idle capacity and backlog in a bounded queue with one arrival count per interval."""


def solve(data, seed):
    service = 64 + seed % 129
    capacity = service * 5
    backlog = 0
    dropped = 0
    idle = 0
    waiting = 0
    peak = 0
    for x in data:
        backlog += x
        if backlog > capacity:
            dropped += backlog - capacity
            backlog = capacity
        if backlog < service:
            idle += service - backlog
            backlog = 0
        else:
            backlog -= service
        waiting += backlog
        if backlog > peak:
            peak = backlog
    return dropped, idle, backlog, waiting, peak


def control(data, seed):
    service = 64 + seed % 129
    limit = service * 4
    queued = lost = waits = high = 0
    for arrivals in data:
        queued += arrivals - service
        if queued < 0:
            queued = 0
        elif queued > limit:
            lost += queued - limit
            queued = limit
        if queued > high:
            high = queued
        waits += queued
    completed = sum(data) - queued - lost
    return lost, len(data) * service - completed, queued, waits, high
