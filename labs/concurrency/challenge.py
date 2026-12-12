"""Can a bounded I/O scheduler avoid rescanning blocked tenant queues?"""
import asyncio
import hashlib
import platform
from random import Random
from statistics import median
from time import perf_counter_ns as clock

if __package__:
    from .bench import Case, run_case
    from .fair import FairQueue
    from .scheduler import Controller, Job, Outcome, Pool
    from .virtual import simulate
else:
    from bench import Case, run_case
    from fair import FairQueue
    from scheduler import Controller, Job, Outcome, Pool
    from virtual import simulate


class Retained(FairQueue):
    """Cache the minimum eligible cost across safe appends and failed polls."""
    _minimum = None

    def add(self, key, tenant, cost):
        super().add(key, tenant, cost)
        # A cheaper job could be behind another job or a bypass barrier.
        if self._minimum is not None and cost < self._minimum:
            self._minimum = None

    def remove(self, key):
        removed = super().remove(key)
        if removed:
            self._minimum = None
        return removed

    def needed(self):
        if self._minimum is None:
            self._minimum = super().needed()
        return self._minimum

    def pop(self, available_units):
        if (self._minimum is not None and type(available_units) is int
                and 0 <= available_units < self._minimum):
            return None
        # Never scan ahead for the minimum. The second head might already fit.
        key = super().pop(available_units)
        if key is not None:
            self._minimum = None
        return key


class OneScan(Retained):
    """Comparator combining an unsuccessful pop and the next needed query."""
    def add(self, key, tenant, cost):
        FairQueue.add(self, key, tenant, cost)
        self._minimum = None

    def _candidates(self):
        floor = None
        for item in super()._candidates():
            yield item
            if floor is None or item[3] < floor:
                floor = item[3]
        self._minimum = floor  # Only after a complete traversal.


QUEUES = (FairQueue, OneScan, Retained)
WIDTH, UNITS, WINDOW = 16, 4096, 1 / 4
GAP, SERVICE = 1 / 4096, 1 / 1024


def check_changes():
    rng = Random(237)
    weights = {str(i): 1 + i % 4 for i in range(23)}
    for cap in (0, 1, 3, 11):
        queues = [kind(weights, max_bypass=cap) for kind in QUEUES]
        live = {}
        for key in range(2000):
            draw = rng.random()
            if not live or (draw < .43 and len(live) < 90):
                args = (key, str(rng.randrange(23)), rng.randint(1, 32))
                for q in queues:
                    q.add(*args)
                live[key] = True
            elif draw < .61:
                target = rng.choice(tuple(live))
                del live[target]
                if not all(q.remove(target) for q in queues):
                    raise AssertionError("missing cancellation")
            else:
                budget = rng.randrange(34)
                results = [q.pop(budget) for q in queues]
                if len(set(results)) > 1:
                    raise AssertionError("turn changed")
                if results[0] is not None:
                    del live[results[0]]
            if any(len(q) != len(live) for q in queues):
                raise AssertionError("incorrect size")
            if rng.random() < .6 and len({q.needed() for q in queues}) != 1:
                raise AssertionError("incorrect threshold")


def queue_trial(kind, jobs, blocked):
    """Preload half, then append one job per poll."""
    mid = len(jobs) // 2
    start = clock()
    q = kind()
    for i in range(mid):
        q.add(i, jobs[i].tenant, jobs[i].cost)
    q.needed()
    ready = clock()
    observed = []
    for i in range(mid, len(jobs)):
        q.add(i, jobs[i].tenant, jobs[i].cost)
        key = q.pop(1 if blocked else UNITS)
        observed.append(q.needed() if key is None else -1 - key)
    end = clock()
    # In a blocked run no head changes. Otherwise every first head fits.
    heads = {}
    for i, job in enumerate(jobs):
        heads.setdefault(job.tenant, job.cost)
        if i >= mid and observed[i - mid] != (min(heads.values()) if blocked else mid - i - 1):
            raise AssertionError("incorrect poll result")
    return ready - start, end - ready


async def fifo(jobs, gate, read, now):
    """Specialized control. All pending work fits after a single release."""
    queue = asyncio.Queue(len(jobs))
    rows = [None] * len(jobs)

    async def worker():
        while (item := await queue.get()) is not None:
            i, job, submitted = item
            ticket = gate.acquire(job.cost)
            if ticket is None:
                await asyncio.sleep(gate.delay(job.cost))
                ticket = gate.acquire(job.cost)
                if ticket is None:
                    raise AssertionError("FIFO assumptions violated")
            started = now()
            value = await read(job)
            gate.finish(ticket)
            rows[i] = Outcome(job, value, None, 1, submitted, started, now())

    workers = [asyncio.create_task(worker()) for _ in range(WIDTH)]
    for i, job in enumerate(jobs):
        await asyncio.sleep(GAP)
        await queue.put((i, job, now()))
    for _ in workers:
        await queue.put(None)
    await asyncio.gather(*workers)
    return rows


async def run_pool(kind, jobs, blocked):
    now = asyncio.get_running_loop().time
    gate = Controller(units=UNITS, unit_window=WINDOW, initial=WIDTH,
                      maximum=WIDTH, adaptive=False, clock=now)
    if blocked:
        gate.finish(gate.acquire(UNITS - 1))

    async def read(job):
        await asyncio.sleep(SERVICE)
        return hashlib.sha256(job.payload).digest()

    if kind is fifo:
        return await fifo(jobs, gate, read, now)
    async with Pool(read, gate, capacity=len(jobs)) as pool:
        if kind is not FairQueue:
            pool._ready = kind()  # Only this empty instance, before submission.
        handles = []
        for job in jobs:
            await asyncio.sleep(GAP)
            handles.append(await pool.submit(job))
    return [handle.result() for handle in handles]


def replay(kind, jobs, expected, blocked):
    start = clock()
    rows = simulate(run_pool(kind, jobs, blocked))
    elapsed = clock() - start
    if len(rows) != len(jobs):
        raise AssertionError("missing output")
    for i, row in enumerate(rows):
        due = WINDOW + (i // WIDTH) * SERVICE if blocked else (i + 1) * GAP
        if (row.job is not jobs[i] or row.attempts != 1 or row.unwrap() != expected[i]
                or row.submitted_at != (i + 1) * GAP
                or row.started_at != due or row.finished_at != due + SERVICE):
            raise AssertionError(f"dispatch or digest mismatch at job {i}")
    return elapsed


def bypass(kind):
    """A cheaper second head fits, followed by the original first head."""
    q = kind()
    for i in range(384):
        q.add(i, str(i), 2 if i % 2 else 8)
    start = clock()
    order = [q.pop(budget) for budget in (2, 8) * 192]
    elapsed = clock() - start
    if order != [i ^ 1 for i in range(384)]:
        raise AssertionError("invalid bypass order")
    return elapsed


def capacity_sweep(jobs):
    """Probe the adaptive policy at other device limits. Omit partial times."""
    print("Virtual ms for 96 reads, or completed/96 when the retry cap binds.")
    print("ceiling    workers4   workers16    adaptive     matched")
    for limit in (1, 2, 4, 5, 8, 16):
        case = Case("width", .016, .008, ceiling=limit)
        cells = []
        # The benchmark's workers5 policy takes its width from case.ceiling.
        for policy in ("workers4", "workers16", "adaptive", "workers5"):
            row = simulate(run_case(case, policy, jobs, 173, virtual=True))
            count = row["successful"]
            cells.append(f"{row['seconds'] * 1000:.2f}" if count == len(jobs)
                         else f"{count}/{len(jobs)}")
        print(f"{limit:7}", *(f"{cell:>11}" for cell in cells))


def main():
    check_changes()
    rng = Random(173)
    blobs = [rng.randbytes(rng.choice((2, 4, 8)) * 1024) for _ in range(384)]
    batch = [Job(str(i), p, len(p) // 1024, str(i)) for i, p in enumerate(blobs)]
    print(platform.python_implementation(), platform.python_version(), platform.machine())
    print("8,000 operations checked. Five shuffled rounds after one warmup.")
    print("Wall ms for local replays. Device waits are simulated.")
    print("workload  jobs tenants queue         setup ms   warm ms   replay ms")
    for n, tenants, blocked in ((384, 384, True), (64, 64, True), (384, 1, True), (384, 384, False)):
        jobs = batch[:n] if tenants == n else [Job(j.key, j.payload, j.cost) for j in batch[:n]]
        expected = [hashlib.sha256(job.payload).digest() for job in jobs]
        order = [*QUEUES, fifo]
        times = {kind: [] for kind in order}
        for trial in range(6):
            rng.shuffle(order)
            for kind in order:
                parts = () if kind is fifo else queue_trial(kind, jobs, blocked)
                elapsed = replay(kind, jobs, expected, blocked)
                if trial:
                    times[kind].append((*parts, elapsed))
        for kind, samples in times.items():
            values = [median(col) / 1e6 for col in zip(*samples)]
            label = "blocked" if blocked else "open"
            print(f"{label:9} {n:4} {tenants:7} {kind.__name__:11}",
                  " ".join(f"{x:10.4f}" for x in values).rjust(32))
    trials = {kind: [] for kind in QUEUES}
    for trial in range(6):
        for kind in rng.sample(QUEUES, len(QUEUES)):
            elapsed = bypass(kind)
            if trial:
                trials[kind].append(elapsed)
    for kind, values in trials.items():
        print(f"Second head fits, 384 pops, {kind.__name__} {median(values) / 1e6:.4f} ms")
    capacity_sweep(batch[:96])


if __name__ == "__main__":
    main()
