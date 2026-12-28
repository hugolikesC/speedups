# Can bounded deferral survive a better cache policy?

## New application

Each key names an immutable warehouse schedule containing half-open dock
reservations. Each output asks how many docks are occupied in one of 96
slots, tagged with page and row number. A direct query scans the intervals.
A reusable profile adds one at each start and subtracts one at each end,
then takes 96 prefix sums. Looking up a slot in that profile gives exactly
the direct count, including adjacent bookings that meet at the same slot.

The inputs use local deterministic seeds 303 and 701. Seven busy depots
have 384–511 intervals each, ten regional depots have 64–111 each, and
180 temporary sites have 2–7 each. The seeds vary schedule lengths, endpoint
locations, query slots and ordering within each cohort. They do not vary
the number of keys in each cohort.

## Competitors

* **Direct** scans just the requested slot with one or two comparisons per
  interval. It builds no profiles.
* **Group** collects all positions for each distinct site within a page.
  It scans a singleton directly and builds a single profile for each other
  site. It uses no persistent cache. This strong competitor can afford one
  pending index per distinct site in a page, up to 180 in this test.
* **LRU** admits every new key and evicts the least recent key at capacity.
* **Seg** keeps an ordered probation queue and a protected queue. A second
  reference promotes a probation entry. Promotion at the protected limit
  demotes the oldest protected key. New admissions evict from probation.
  Seven protected entries leave at least one probation slot out of eight.
* **Age** adds a reset after two successive nonempty pages without either
  a promotion or a protected hit. This discards the protected entries.
  It uses only past information and deliberately risks losing returning
  customers after an idle period.

## General change

The three cache policies also run with deferred computation, prefixed by
`d-`. The cache tracks key references as if the values had already been
computed. A missing key gets a placeholder. The engine keeps evicted real
values available in a temporary dictionary until commit. Each unresolved
key heads a chain of unfilled output positions. A commit drops victims,
derives each pending value once, fills the positions, and retains the value
only if the key still belongs to a queue. Assignment preserves queue order.
A restored victim still counts as a policy miss and gets ordinary admission.

Consequently the technique works with **replacement policies determined by
the reference stream alone**. Each reference makes the same transition as
in the corresponding eager policy. At a window boundary both policies have
identical keys, values, order and policy state. Every derivation corresponds
to the first reference to a key absent at window start, necessarily a miss
for the eager policy. This gives a per-key, per-page upper bound on profile
builds, including with promotions, demotions and the reset rule. It gives
no such comparison across different policies. A policy that inspects a
fresh value to choose its victim would require another argument.

The experiments use K=8 retained profiles, B=12 pending keys and T=256
rows per block. Starting empty, the first window admits eight distinct
pending keys. Commit before exceeding the active pending limit and at page
or block end. Scratch space is bounded by eight victims, twelve heads and
256 linked positions in the result, with at most eight actual retained
profiles across the queues and victims plus one transient profile. This
counts payloads and entries, not Python object bytes. Pure callbacks,
unchanging data and indexable batches are required. Answers retain input
order even though evaluation order changes. No later page is inspected.

## Stronger application-specific challenge

**Pin** keeps the first eight sites seen with at least as many intervals
as slots in a day. That simple test uses the known schedule length. It
coalesces the remaining keys in groups of at most twelve distinct sites,
scanning singletons directly and building profiles only for repeated keys.
It gets the same persistent profile budget and pending key limit as the
deferred policies. It has no access to later requests. Its weakness is that
large schedules need not receive frequent queries.

**d-one** gives deferred segmentation access to the same direct point
operation. At commit, an unresolved key with just one output and no
remaining cache slot cannot benefit from profile construction. Evaluate
that point directly. For all other keys keep the normal algorithm. This
shortcut requires a point operation equivalent to the two callbacks
composed. It leaves cache state unchanged. Every replaced build still
visits the same intervals, but avoids the profile array and prefix sum.

## How work was counted

Run `python3 -B independent.py` in this directory. Each method starts
empty for every family and seed. All receive the same input arrays.
Generating those shared snapshots creates 197 schedules with 4,879 and
4,842 intervals respectively. No method indexes the schedules in advance.
Every method reads and answers each row once, with the additional work
below. Full output lists, including the page and position tags, are checked
against direct filtering after later calls and engine destruction.

Each profile build initializes a 97-entry difference array, visits every
reservation once, performs two endpoint updates per visit and 96 prefix
additions, and copies 97 slots to the result tuple. A point query visits
every reservation once, testing the lower bound then the upper bound only
if needed and incrementing once per match. The script reports visits,
additions and endpoint comparisons separately.

Logical map operations count each get, pop, update, membership check,
recency move and traversed or cleared entry. Each linked row also writes
a predecessor, reads it and revisits the argument. Singleton tests are
separately counted. A successful singleton test doubles as its link read.
Pin reports schedule length checks, and the experiment reports commits
and resets. These units exclude allocation costs, control branches,
instrumentation, hash internals and final object destruction. They are
not elapsed times and are not interchangeable.

## Results

**This is a niche optimization.** Deferral reduces expensive work against
the same online policy. The stronger baseline beats the improved method on
several important costs in the workload most favorable to deferral.

The report warms the seven busy depots with two requests each. Each of
five subsequent pages scans 36 fresh sites, queries the seven busy sites,
then makes five passes over ten regional sites in a shuffled order. This
pairs scan pollution with repeated requests just beyond cache capacity.
The table sums both seeds, **958 ordered answers** across 12 pages.

| Method | Builds | Points | Intervals | Adds | Comparisons | Map ops | Linked rows |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direct | 0 | 958 | 88549 | 22295 | 134937 | 0 | 0 |
| Group | 114 | 430 | 48227 | 49608 | 50703 | 3004 | 958 |
| Pin | 106 | 360 | 15661 | 38575 | 2497 | 3524 | 810 |
| LRU | 944 | 0 | 82207 | 255038 | 0 | 2844 | 0 |
| Seg | 874 | 0 | 50497 | 184898 | 0 | 3662 | 0 |
| d-lru | 544 | 0 | 48227 | 148678 | 0 | 8296 | 758 |
| d-seg | 474 | 0 | 16517 | 78538 | 0 | 8354 | 888 |
| d-one | 144 | 330 | 16517 | 44180 | 2274 | 8354 | 888 |

Adding deferral to Seg avoided 400 builds and 33,980 interval visits.
To break even, that saved work must cover 4,692 additional map operations,
888 linked positions and 42 commits. The direct singleton option replaced
330 builds with scans and removed another 34,358 additions at the cost
of 2,274 comparisons and 420 singleton tests.

The challenge succeeds. Pin also spent 96 schedule length checks, 450
singleton tests and 40 commits. Even so, it visited 856 fewer intervals,
built 38 fewer arrays and did 4,830 fewer map operations than d-one,
while doing 223 more interval comparisons. Busy sites appear early and
also happen to be expensive. Both seeds preserve this favorable correlation.
Ordinary page grouping already matched the original d-lru interval count
with far fewer map operations.

## Where the policies fail

All counts below also sum the two seeds.

* **Shift, 172 outputs.** After warming the busy depots, each of nine pages
  queries the same eight different sites once in shuffled order. The seven
  protected slots become stale. Eager LRU and d-lru each build 30 profiles
  and visit 7,698 intervals. Eager LRU needs 358 map operations versus
  624 for d-lru. The d-seg method builds 142 profiles and visits 17,181
  intervals. Aging reduces that to 58 builds and 10,074 visits. Pin
  visits 16,882 intervals. No method knows the working set changed.
* **Pause, 344 outputs.** Insert two scan-only pages before returning to
  the busy depots and repeat. The age rule now discards useful protection.
  The d-age method visits 20,384 intervals versus 7,700 for d-seg. Eager
  Seg matches those 7,700 with 1,290 map operations versus 3,516 for
  d-seg. Any fixed inactivity cutoff can be attacked by returning just
  after it expires.
* **Fresh, 360 outputs.** Scan the temporary sites exactly once. Every
  method visits 1,680 intervals. Direct needs 409 additions and 2,485
  comparisons. Even d-one still constructs 248 profiles and spends
  4,686 map operations. A known one-off export can select Direct at entry
  without sampling or building a cache.

The per-key bound holds for demand-driven policies whose transition and
victim decisions depend only on the reference stream, with no prefetch or
value-dependent admission. This is the transferable part. The script checks
all length-six sequences over three keys under three policies and three
capacity or block settings, 6,561 trials in total. Every page checks
per-key calls, exact tagged results, recency order, protection and reset
state against the corresponding eager implementation. It retains earlier
answers through later calls. The tests found no output or policy mismatch.
The bound and examples build on standard memoization, segmented recency,
batch grouping and request coalescing. No novelty or timing claim follows.
