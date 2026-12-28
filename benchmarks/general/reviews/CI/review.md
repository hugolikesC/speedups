# When an early witness keeps changing

**Verdict — niche optimization.** Cached bounds avoided substantial schedule checks on rolling updates. A simpler FIFO competitor beat the original ordered method on both rolling streams. The advantage of ordered refresh is a bound on work per answer. It can keep rechecking a volatile first row indefinitely while a stable replacement witness sits one row away.

## Transfer and controls

A dispatch service asks whether at least k crews could complete their respective schedules. Each crew has 24 jobs in a fixed order. Start each job at the later of its release time and the previous finish. A crew qualifies if every deadline is met. Starting later cannot rescue a missed deadline. Schedules are immutable, independent and explicit. Shared vehicles, reassignment across crews or an observable choice of crew would change the problem.

`Engine(rows, mode).apply(edits, thresholds)` replaces indexed schedules in order, then returns a tuple of exact Booleans in threshold order, including repeats. A custom pure binary scorer can replace `feasible`. No method sees future batches. The test oracle recomputes all scores from cumulative work and unavoidable idle time. It checks each reply, retains it across later calls and checks it again after dropping the engine.

- **Direct** scans in index order until known successes reach k or even counting all unknowns cannot reach k.
- **Eager** scores each row at setup. A dictionary coalesces all writes per position per batch. It maintains the exact total and needs one comparison per threshold.
- **Ordered** caches the interval from known successes through known successes plus unknown count. An edit invalidates only a previously known position. It evaluates the smallest unknown index until the interval decides the answer. A heap orders sparse invalidations. A reverse scan creates a stack instead when twice the batch size reaches the explored prefix length and something was invalidated.
- **FIFO** uses the same interval, taking the unexamined suffix before expired rows in first-expired order. An implicit suffix cursor and a deque avoid the heap and rebuild. This is a strong alternative when total work matters more than a single expensive refresh.

## Improvement with a bounded cost

**Probe** follows Ordered but earns one credit per ordinary evaluation, capped at four. When the result is undecided, a previously scored row is stale, an unexplored suffix remains and four credits are available, it spends all four to score the next suffix row. Allow at most one such deviation per threshold. A new stable witness can make later edits irrelevant. Four is a policy choice imposing a 25% worst-case allowance for extra calls over the stream.

Before each ordinary evaluation, all preceding indices are known. If a fresh ordered scan could already decide from those preceding indices, the tighter cached interval would decide too. Thus if Direct spends d calls on a threshold, Probe spends at most d ordinary calls and at most one extra. With D direct calls over the stream, N initial rows and V distinct replacements summed within batches, Probe makes at most **min(N + V, D + floor(D/4))** calls. Every probe consumes four earned credits, and no row version is evaluated twice. This bound applies only to calls. A single extra check could be expensive.

## Evidence

Run `python3 -B independent.py` on Python 3.10+. Each run below has 128 crews and 80 single-threshold batches. The two fresh seeds are 37 and 91. The first batch has no edits. The separate exhaustive check covers 1,152 two-batch histories of three binary rows, including repeated writes, empty requests and reordered thresholds.

Each cell gives **schedule evaluations / individual jobs visited**, including setup. Late failures can be cheaper than a full schedule. All methods produce identical ordered replies.

| Stream and seed | Direct | Eager | FIFO | Ordered | Probe |
|---|---:|---:|---:|---:|---:|
| Rolling 37 | 5,839 / 95,250 | 905 / 15,413 | 404 / 6,774 | 557 / 9,417 | 550 / 9,253 |
| Rolling 91 | 5,696 / 97,815 | 914 / 15,911 | 438 / 7,558 | 548 / 9,596 | 546 / 9,549 |
| Standby 37 and 91, each | 80 / 1,920 | 207 / 4,968 | 2 / 48 | 80 / 1,920 | 5 / 120 |
| Only first 37 | 80 / 1,920 | 207 / 4,524 | 207 / 4,524 | 80 / 1,920 | 99 / 2,293 |
| Only first 91 | 80 / 1,920 | 207 / 4,541 | 207 / 4,541 | 80 / 1,920 | 99 / 2,316 |
| Shift 37 | 80 / 1,920 | 334 / 7,572 | 149 / 3,132 | 80 / 1,920 | 25 / 576 |
| Shift 91 | 80 / 1,920 | 334 / 7,589 | 149 / 3,149 | 80 / 1,920 | 25 / 589 |
| Full 37 | 7,819 / 133,857 | 10,240 / 175,552 | 7,853 / 134,330 | 7,819 / 133,857 | 7,827 / 133,974 |
| Full 91 | 7,791 / 132,623 | 10,240 / 175,008 | 7,775 / 132,812 | 7,791 / 132,623 | 7,793 / 132,640 |

Rolling uses changing deadlines, thresholds cycling through 8, 35, 56 and 20 every five batches, and 12 writes per refresh, nine concentrated in the first 16 crews. Of 948 writes, 777 and 786 respectively survived coalescing. There were 60 and 62 true answers. Full replaces all crews on every refresh, with 10,112 writes and 77 true answers per seed. It falsifies any expectation of unconditional savings. Even FIFO's smaller call count on Full 91 conceals **more** job visits than Direct.

Three constructed attacks require one feasible crew. Crew zero changes on every refresh and remains feasible. All 80 answers are true, but each method must establish that from the current input.

- **Standby** has other feasible crews. Ordered continually revalidates crew zero. FIFO finds a stable alternative on the next request. Probe finds it on the fifth.
- **Only first** makes every other crew miss a late deadline. FIFO's second request evaluates N schedules against one for Ordered, an unbounded ratio as N grows. Probe spends at most two on a request here. The losing probes cost 373 and 396 extra job visits in total.
- **Shift** starts like Only first. All crews receive feasible replacements at batch 21, for 206 writes in all. Probe discovers an alternative on the shift change. It makes 25 evaluations with a peak of two per answer, versus FIFO's 149 with a peak of 128 and Ordered's 80 with a peak of one. The frequency of such changes in practice is unknown.

## Maintenance and selection

Direct and the three lazy methods copy N row references and store every edit. Eager initializes N scores, processes every edit through a temporary dictionary and updates one cached score per distinct position. The three lazy methods check prefix membership per edit, write one score slot per invalidation or evaluation, and update both interval endpoints at each such event. Heap operations cost O(log(N+1)). Stack and deque operations cost amortized O(1). Rebuild scans total at most twice the edit count. In addition to the rows, lazy storage is at most 2N logical score and queue entries. The printed peak excludes allocation slack and Eager's temporary dictionary of up to N keys.

For Shift 37, Probe spent 130 threshold comparisons, 83 cached-slot reads during edits, 24 invalidations, 11 heap insertions and 11 removals, 17 scanned prefix slots, 13 stack insertions, eight stack removals and 25 credit decisions, five of which selected a probe. It peaked at 11 extra entries. Direct spent 240 comparisons and no cache work. Probe avoids 1,344 job visits here. At a uniform cost per job, it wins only if the cost of those visits exceeds its additional non-job work. The program prints corresponding counters for every stream, with setup separated. There are no timing claims.

Use Direct for known full refreshes, FIFO when amortized work dominates and a cold suffix scan is affordable, and Ordered for a strict bound relative to direct evaluation. Probe offers a middle ground for expensive checks with shifting witnesses. It cannot discover a new suffix witness once the whole prefix has been explored. The technique builds on short-circuit evaluation, incremental maintenance, work queues and budgeted exploration. No novelty claim.
