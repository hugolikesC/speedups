"""How long do parcels wait when the next free one of three benches takes each incoming job?"""


def solve(seed, n):
    stream = seed
    arrival = 0
    bench_a = 0
    bench_b = 0
    bench_c = 0
    total_wait = 0
    delayed = 0
    last = 0
    for parcel in range(n):
        stream = (1103515245 * stream + 12345) % 2147483648
        arrival += 1 + stream // 8192 % 8
        service = 3 + stream // 64 % 22
        if bench_a <= bench_b and bench_a <= bench_c:
            free = bench_a
            bench_a = (arrival if arrival >= free else free) + service
        elif bench_b <= bench_c:
            free = bench_b
            bench_b = (arrival if arrival >= free else free) + service
        else:
            free = bench_c
            bench_c = (arrival if arrival >= free else free) + service
        if free > arrival:
            total_wait += free - arrival
            delayed += 1
            finish = free + service
        else:
            finish = arrival + service
        if finish > last:
            last = finish
    return total_wait, delayed, last


def control(seed, n):
    from heapq import heapreplace

    stream = seed
    free = [0, 0, 0]
    clock = waiting = count = 0
    for _ in range(n):
        stream = (1103515245 * stream + 12345) % 2147483648
        clock += stream // 8192 % 8 + 1
        start = free[0]
        if start > clock:
            waiting += start - clock
            count += 1
        else:
            start = clock
        heapreplace(free, start + stream // 64 % 22 + 3)
    return waiting, count, max(free)
