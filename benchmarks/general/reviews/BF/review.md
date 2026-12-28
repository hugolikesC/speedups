# When a shifted carton number invalidates every jump

**This is a niche optimization for repeated stateful scans.** A passive
counter can defeat exact entry-state caching across an entire unchanged
suffix. Moving the counter to output materialization recovers those jumps.
A purpose-built repair algorithm can still inspect fewer items. A change
in the actual packing state can defeat both approaches.

## Transfer contract and attack

Pack positive integer widths in order, without rearranging them. The
capacity is 120 and no item exceeds it. If the next item would overflow
the current carton, seal it and start the next one with that item. The
complete answer is the final pair (load, number sealed) and a fresh list
of every (zero-based triggering index, (zero-based carton number, sealed
load)) in order. The empty answer has both counters zero. The final open
carton stays open. Every query follows one supplied splice of a plain
list, except the first query, which loads the initial list. All engines
see the same actions and edit positions.

The direct loop emits final records in one pass. The **raw** cache carries
both load and serial in its entry key. The **factored** cache carries
only load and emits the sealed load. `number_reply` assigns serials in
order in a second pass over the engine's fresh list. It returns the
initial serial plus the number of emissions as the final counter.
`number_step` supplies the equivalent raw transition. Neither form
coalesces equal events.

This transformation applies when each event advances a passive serial
once and neither future decisions nor the unnumbered payload depends on
that serial. Inductively, after any prefix the two runs have the same
active state and the next serial is the starting serial plus the prefix
event count. Ordered enumeration therefore restores every tag, even for
several identical events from one action. It would be wrong to drop the
serial if carton capacities alternated between 10 and 9. For widths
10, 6, 4 the second carton would overflow at 4 under the alternating rule.

## A stronger competitor

`Repair` retains one signed load per action in place of the widths. A
negative value marks the first item after a break. Its magnitude is that
item's width. Otherwise the width is the checkpoint minus the previous
absolute load. Positive widths make the encoding unambiguous.

Two cuts identify the incoming load before the splice and the old load
before its untouched suffix. Process inserted items and decode suffix
widths only until the loads agree at aligned positions. From that point
all remaining decisions and local loads agree by induction. Two binary
searches delimit the affected records. Keep the prefix, replace the
changed middle and shift the suffix indices and serials. A break at the
first reused item belongs to the suffix. Copy the list for each caller so
later edits cannot corrupt saved results.

The standalone `Blocks` ablation and repair share a flat list of pieces,
initially 64 items each. Splices split only boundary pieces. Rank discovery
scans piece lengths, and insertion can shift piece references. Repeated
splits can fragment this simple index down to one item per piece. Blocks
checks one memo per piece. The optional paired test uses the existing AVL
replay implementation, including its default guard, without changing it.

## Attempt to falsify the shortcut

Each row includes a cold scan of 3,072 items and 20 edited scans. A step
is one actual evaluation of the packing rule. Repair inlines it, while the
jump engines call it. The last column counts records delivered **by each
method**. The AVL columns use the original implementation.

| Edit family | Seed | Direct steps | Repair | Blocks raw | Blocks factored | AVL raw | AVL factored | Records |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Separator | 83 | 64,522 | 3,102 | 64,522 | 4,362 | 64,522 | 4,042 | 5,365 |
| Separator | 619 | 64,522 | 3,102 | 64,522 | 4,362 | 64,522 | 4,042 | 5,281 |
| Scattered | 83 | 64,512 | 8,919 | 10,496 | 9,984 | 10,224 | 9,696 | 5,368 |
| Scattered | 619 | 64,512 | 9,411 | 10,430 | 10,430 | 10,320 | 10,320 | 5,272 |
| Phase | 83, 619 each | 64,522 | 64,522 | 64,522 | 64,522 | 64,522 | 64,522 | 32,245 |

- **Separator.** Alternate prepending and removing one full carton on
  mixed widths from 3 to 16. After one unchanged item the load agrees,
  while every later serial differs. Factoring avoids 60,480 AVL step
  calls per seed. Repair needs only 30 steps beyond startup, versus 970
  for factored AVL.
- **Scattered.** Replace two consecutive items at random ranks with new
  widths from 1 to 24. The serial change often disappears by itself.
  Factoring saves 528 steps on one seed and zero on the other. Repair
  evaluates fewer items but also pays for rank scans and state writes.
- **Phase.** Repeat widths p and 120−p, with p drawn from 63 to 103.
  Alternate inserting and removing a leading 1. Ordinary packing fills
  each pair exactly. The extra unit makes the first pair overflow, so
  breaks move to the other member of each pair. Loads never agree at an
  aligned seam. Every approach processes every item. Both jump engines
  incur extra maintenance, and factoring rewrites 32,245 output slots.

## Accounting and limits

For the separator on seed 83, each engine starts by copying 3,072 item
references. The direct list shifts 61,440 item positions across the
edits. The following counts include startup and all edits.

- Blocks and repair start with 48 pieces. They copy 3,082 total item
  slots, create 58 pieces, discard 10, inspect 10 pieces to locate cuts
  and shift 960 piece references. Both Blocks variants probe 1,018
  times. Factoring reduces saves from 1,018 to 78 and logged events from
  5,365 to 365. Repair writes 3,102 checkpoints, makes 340 binary search
  comparisons and visits 98 pieces during repair. It builds 5,365
  internal output slots including 5,100 suffix retags, then copies the
  5,365 result references for callers.
- The AVL starts with 64 leaves and 63 branches. In total it creates
  84 leaves and 283 branches, copies 4,042 leaf and 1,930 temporary slots,
  visits 140 boundary nodes and makes 260 join calls. Raw replay makes
  1,016 probes and saves, plus 1,651 plain node visits on 13 bypasses.
  Factoring uses 387 probes, 120 state comparisons, 267 saves, 325 logged
  events, 183 trace forks and 2,667 trace visits. It writes all 5,365
  records and then replaces each with its numbered form.

The program prints cold and cumulative counters. `steps` and AVL `calls`
count the same work. Raw numbering advances the counter per step and
tags each freshly emitted event. Factored `retags` are extra writes.
`logged` counts the records stored on misses. Each index holds one live
action or checkpoint per input position plus its pieces, cached states
and retained logs. Here each item emits at most once, so retained logs
are linear in input length. Returned lists also take linear space in the
number of emissions. Counts exclude test comparisons, data generation
and allocator internals.

Choose factoring when the counter is provably passive and savings from
additional hits justify a full output pass. For dense traces or one-shot
inputs, start with the direct loop. An output-heavy hit still pays for
every record, and plain list edits can be costly even when no transitions
are saved. The data establish no elapsed-time result. The techniques
draw on incremental recomputation to state convergence and separation
of running counts from ordered event generation.

## Reproduction

Run `python3 -B independent.py` with Python 3.10+ for the standalone
comparison. For the paired comparison, put the original replay module's
directory on `PYTHONPATH` and run the following command from here.

```sh
python3 -B -c 'from experiment import Replay; from independent import study; study(Replay)'
```

Each variant also checks 500 seeded splices including empty inputs and full
deletions. The tests compare ordered lists and final states, recheck saved
answers after destruction and verify three emissions at one position
starting at serial 37, including two equal payloads.
