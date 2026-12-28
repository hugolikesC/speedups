# When should clients share a jump index?

**Verdict — a niche optimization.** A full graph index does unnecessary
work for a few reachable orbits. Indexing only the requested paths helped
on a display controller with converging trajectories. A simple competitor
matched its callback count and two adverse families exposed large costs.
There is no general speed claim.

## New application and comparison

A display repeats a 13-sample brightness program. At each tick the output
level becomes `(3 * old + target + 2) // 4`. The 3,328 states encode program
phase and 8-bit level. A query returns the end state, accumulated brightness
added to the client's starting total, and a flat stream of (phase, level)
byte pairs on changes of 32-level band. Different phases, initial levels,
lengths and signed starting totals share one rule. A long first run admits
the original index immediately, avoiding repeated warm-up work.

The reusable interface is `Paths(step, share=True).run(start, length, total)`.
Calls are sequential. A pure fixed rule maps each finite integer control
state to a successor, signed increment and immutable bytes. Lengths are
nonnegative. Every factor affecting future actions must be in the state.
The starting total cannot affect control or output. Use a new instance
when the rule changes. Answers must fit in memory.

- The independent oracle executes all actions. The original method decodes
  the full graph after an online threshold and indexes incoming trees.
- The optimized competitor (`share=False`) extends a separate trace from
  each start only on demand. Prefix sums and byte offsets handle shorter
  requests. The first repeated state identifies a cycle for longer lengths.
  All starts already share memoized edges and intern equal byte periods.
  Each distinct period has one growing repeat block capped at 2,048 extra
  bytes. Period equality only permits reusing bytes, never control or gains.
- The improvement publishes a trace's states and offsets only after it can
  answer every remaining length. A trace closes by detecting a cycle or
  reaching an earlier closed trace. A new client may enter at any published
  offset. Attachments point strictly to older closed traces. An attachment
  stores the action count and gain to the terminal cyclic trace and a list
  of just the nonempty byte slices in forward order. Adding a predecessor
  prepends one slice or reuses the list. Whole paths skip silent fragments.
  A partial request follows attachments until its stopping point.

By induction over closure order, every published suffix follows the same
edges as direct execution. Prefix differences handle both gain and output
boundaries. After a full stored cycle the next state is its first state, so
quotient and remainder give complete repeats and the final prefix. Only
closed buffers are referenced by other traces. Replies are immutable bytes.

## Results

Counts sum independent runs on seeds 37 and 83. Each row compares identical
requests and complete output. Each trace method calls the rule once per
discovered state. The original column includes pre-admission calls.
A trace row holds one action's successor and cumulative offsets.

| Family | Requests | Direct actions | Output bytes | Original calls | Either trace calls | Separate / shared trace rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Display, one start | 130 | 154,843 | 190,506 | 6,656 | 67 | 67 / 67 |
| Display, 96 starts | 578 | 360,613 | 442,960 | 6,656 | 1,403 | 5,983 / 1,537 |
| Chain | 1,024 | 664,190 | 1,053 | 384 | 384 | 37,056 / 384 |
| Open cycle | 254 | 31,311 | 2,956 | 2,233 | 254 | 31,311 / 31,311 |

For the 96-start display, the original also made 33,280 graph visits,
1,115 ancestor comparisons and 4,239 tail emission visits. Both alternatives
retained 1,498 logical edge-label bytes across the two runs. The extra
sharing work is visible below. Units within the table have different costs.

| 96-start display | Separate | Shared |
| --- | ---: | ---: |
| Root lookups / traces allocated | 556 / 192 | 326 / 185 |
| Edge-cache probes / trace bytes appended | 5,983 / 6,928 | 1,537 / 1,640 |
| Cycle detector probes / entries released | 6,175 / 5,983 | 1,539 / 1,464 |
| Directory probes / insertion attempts | 0 / 0 | 2,260 / 1,464 |
| Attachments built / whole paths skipped | 0 / 0 | 165 / 309 |
| Trace spans read / attached emission visits | 556 / 0 | 933 / 503 |
| Byte-period key bytes formed / distinct periods | 3,072 / 9 | 32 / 2 |
| Block builds / cumulative bytes built | 19 / 29,200 | 2 / 4,096 |
| Output pieces / logical join bytes | 1,316 / 442,960 | 2,169 / 442,960 |

## Where it loses

- One start needs no directory. Both trace versions built the same 67 rows.
  Sharing added 199 directory probes and 67 insertion attempts while saving
  128 root lookups.
- On a countdown to zero, publishing in increasing order creates one-edge
  attachments. The 640 later requests stopping inside these routes drive
  shared visits to 56,472 spans versus 1,024 for separate traces. The original
  handled all requests with 1,920 graph visits and 1,053 emitting links.
- On a 127-state ring, each start requests 121–126 actions. No trace closes.
  Sharing adds 31,565 directory probes without reuse. Both trace versions
  store every requested action. The original paid 1,979 direct actions,
  254 setup calls, 1,270 graph visits and 238 indexed requests.

For S states, one trace per start can retain O(S²) rows plus their label
bytes. Even shadowed partial traces remain allocated. Cache space also
includes the edge map, directory, byte-period keys and blocks. Discovery
does expected constant dictionary work per row plus label handling and
one publication attempt per closed row. Queries pay for traversed spans,
emitting fragments, block growth, piece references and output delivery.
These bounds assume word-sized arithmetic. Byte counts are logical payloads,
excluding allocator overhead. Skipping steps cannot eliminate dense output.

Decline sharing for a known single start. Favor the original linear-size
graph when many starts may stop inside long tails or short of closure.
Sharing pays only when avoided trace construction and repeat blocks cover
the directory, extra spans and extra pieces. The demonstration implements
both choices without predicting the next request. It uses standard orbit
detection, memoization, prefix sums and persistent lists. No novelty claim.

## Replay

Run `python3 -B independent.py` with Python 3.10+ to compare both trace
methods against direct execution. With the original `experiment.py` on the
import path, include its unchanged engine using

```sh
python3 -B -c 'from experiment import Runs; from independent import check; check(Runs)'
```

The checks also exercise every successor map with one to four states over
10,026 additional requests, with fixed signed gains and sparse labels.
They compare exact types, state, totals and byte order, then recheck saved
answers after later calls and after releasing engine references.
