# Decisions from changing telemetry

Run `python3 -B check.py --seed 3179` with Python 3.10 or later. All readings are synthetic. Each stream has 36 frames and its own seeded random generator.

`cases(seed)` returns two `(name, evaluate, initial, frames)` tuples. Apply each frame's full edit dictionary first. A value of `None` deletes a key. Evaluate the requests in order, keeping duplicates. Missing keys read as `None`.

## Service latency

`g-latency` refreshes 36 service tiles and repeats two pinned tiles. Three services report per frame. Each packet has 48 samples in five-millisecond units. A tile shows `ok` if its nearest-rank 95th percentile meets its local or shared budget. Only a breach triggers a look at the previous packet. One breach gives `watch` and two consecutive breaches of the current budget give `sustained`. A timeout replaces the packet with text and produces `None`. The shared budget changes and one local override disappears and returns.

## Queue displays

`g-signs` has high input churn. A display such as `A00>B00` chooses between two counters. All 40 counters send two-byte packets containing queue length and open desk count, even for unchanged readings. One packet per nine frames goes missing and its key is deleted.

The simulation divides queue length by open desks, rounds up and multiplies by a uniform service interval per hall. The detour must win after walking time. If walking alone would take too long, the display skips the second queue. Missing packets and closed desks can rule out a counter. If neither qualifies, the display returns `None`.

## Checks and scale

The checker counts samples within budget and scores both routes independently. It tests ties, repeated reads, removals and changes to which keys matter. Direct CPU times include copying the initial state, applying edits and building all output lists. They are medians of seven replays of prebuilt frames on CPython 3.15.0, macOS arm64, seed 3179.

| Stream | Direct CPU | Requests | Median keys changed | Prior inputs changed | Answer changed |
| --- | ---: | ---: | ---: | ---: | ---: |
| `g-latency` | 3.768 ms | 1,368 | 7.3% | 166 / 1,330 | 32 / 1,330 |
| `g-signs` | 1.690 ms | 2,880 | 65.4% | 2,646 / 2,800 | 231 / 2,800 |

Key churn uses the union of keys before and after each frame. The last two columns count request positions after frame one, including duplicates. For the signs, 94.5% of requests had a change to at least one key read in the previous frame. Only 8.25% switched answers.
