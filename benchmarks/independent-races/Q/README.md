# How many receipts do two logs share?

A pair of workers records the sequence numbers it has processed from a common journal. Count the numbers present in both logs. Each input is an in-memory tuple of **strictly increasing integers**, as an append-only reader could supply. Each worker records an ID at most once. An ID present in both logs contributes exactly one. Parsing, sorting, deduplication and reading from storage are outside this task. There is no index, previous answer or cross-request cache.

Run the checks from this directory with Python 3.10 or later.

```sh
python3 -B check.py
python3 -B check.py --seed 29 --times
```

The checker compares three procedures to an independent one-at-a-time merge. It exhausts 16,384 pairs of small logs, tests boundary positions and checks that closing a suspended generator leaves other requests intact. The optional timing runs each procedure separately, including setup and completion. It uses one warmup and seven measured rounds in shuffled order.

## Three requests

Each synthetic request supplies the same two 12,288-entry columns to every procedure. The table shows illustrative median CPU microseconds for the command above. Lower is faster.

| Request | Shared IDs | Direct | Ranges | Leaps |
| --- | ---: | ---: | ---: | ---: |
| Replicas with short gaps | 12,201 | 274 | 30 | 692 |
| Long alternating assignments | 22 | 371 | 290 | 30 |
| Short alternating assignments | 604 | 394 | 509 | 554 |

The replicas miss occasional stretches independently. The two other feeds model workers taking turns, with occasional shared handoff markers and some IDs assigned elsewhere. Short bursts leave few long runs or large gaps. The ordinary method won there. These isolated timings do not include scheduling two procedures together.

## Why the answers agree

**Direct** handles empty or disjoint logs immediately. A gapless log covers an integer interval, so two binary searches count matches in the other log. Otherwise a set holds the smaller log. Removing the other log's IDs and measuring the size decrease counts each common ID once.

**Ranges** takes up to 256 entries from each side. The smaller endpoint defines a cutoff. Retiring both prefixes through that cutoff leaves no possible match between the retired entries and either suffix. At least one cursor advances by 256 entries or reaches the end. Disjoint prefixes contribute zero. A prefix of length `k` spans every integer between its endpoints exactly when their difference is `k - 1`. This permits the same binary-search count on a local interval. Irregular pairs use the direct set operation on bounded slices. The generator pauses after eight block pairs or one local set operation, whichever comes first.

**Leaps** compares the current IDs. Equality contributes one and advances both cursors. Otherwise the smaller side can skip every entry below the larger ID. A binary search covers at most 4,095 additional positions, so each cursor advance is at most 4,096. The generator pauses after 32 such iterations.

Both generators advance on every iteration and keep all progress local. Large gaps favor leaps, while thousands of matches require individual comparisons there. Unsorted logs, duplicate entries or fractional positions break the assumptions behind these shortcuts.
