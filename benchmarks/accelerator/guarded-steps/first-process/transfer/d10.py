"""How much work is dropped when a service scales its worker pool in response to bursts?"""


def initial(seed):
    return seed + 13, 2 + seed % 4, 0, 0, 0, seed // 7 % 40, 0, 0, 0


def step(source, workers, burst, idle, cooldown, queue, done, dropped, cost):
    source = (1103515245 * source + 12345) % 2147483648
    arrivals = 5 + source // 65536 % 29
    if burst == 0 and source % 113 < 5:
        burst = 2 + source // 137 % 9
    if burst > 0:
        arrivals += 80 + source // 8192 % 48
        burst -= 1
    queue += arrivals
    capacity = workers * 8
    cost += workers
    taken = capacity if queue >= capacity else queue
    done += taken
    queue -= taken
    if queue > 192:
        dropped += queue - 192
        queue = 192
    if 2 * taken < capacity:
        idle += 1
    else:
        idle = 0
    if cooldown > 0:
        cooldown -= 1
    elif queue > capacity and workers < 12:
        workers += 2 if workers < 11 else 1
        cooldown = 3
    elif idle >= 5 and workers > 1:
        workers -= 1
        cooldown = 2
        idle = 0
    return source, workers, burst, idle, cooldown, queue, done, dropped, cost


def control(state, ticks):
    source, workers, burst, idle, cooldown, queue, done, dropped, cost = state
    for _ in range(ticks):
        source = (1103515245 * source + 12345) % 2147483648
        if not burst and source % 113 < 5:
            burst = 2 + source // 137 % 9
        demand = queue + 5 + source // 65536 % 29
        if burst:
            demand += 80 + source // 8192 % 48
            burst -= 1
        cost += workers
        capacity = workers * 8
        idle = idle + 1 if demand < 4 * workers else 0
        if demand <= capacity:
            done += demand
            queue = 0
        else:
            done += capacity
            queue = min(192, demand - capacity)
            dropped += demand - capacity - queue
        if cooldown:
            cooldown -= 1
        elif queue > capacity and workers < 12:
            workers = min(12, workers + 2)
            cooldown = 3
        elif workers > 1 and idle >= 5:
            workers -= 1
            cooldown = 2
            idle = 0
    return source, workers, burst, idle, cooldown, queue, done, dropped, cost
