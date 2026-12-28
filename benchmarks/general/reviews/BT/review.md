# When a decisive row becomes expensive

**Verdict — a useful niche optimization.** Tracking one decisive row works
well for a stable witness under unrelated edits. It can also lock onto
a much more expensive witness after a cheap one becomes available. On two
booking streams the fresh scan and the reviewed watch each made 129 predicate
calls, but the watch read 3,202 cells against 154 for the scan. No incorrect
Boolean answer was found.

## Transfer to reservations

A batch changes a fixed integer array in order, then asks whether any room is
available. The first five streams have 96 rooms. A selector chooses one of two
eight-period calendars per room. Six open periods suffice. The final two
streams use two rooms. A room qualifies with a day pass or positive spot
capacity in every one of 24 hours. Each stream has 128 batches.

The scan starts at row zero. Hint and Watch run the reviewed implementation
with tracing off and on. Owners is an independent baseline given contiguous
room blocks and a shared suffix. It computes all flags on the first batch,
then recomputes each edited owner once and maintains the number of decisive
flags. A shared write requires all rows. Links is the general alternative
below and receives no ownership metadata.

Each entry gives predicate calls / cell reads, including discovery. The
first two streams have one stable winner, the third none. Walk moves the
winner with 16 gaps. Global changes the shared threshold every batch.

| Stream | Scan | Hint | Watch | Owners | Links |
|---|---:|---:|---:|---:|---:|
| Front | 128 / 1152 | 128 / 1152 | 2 / 18 | 223 / 2007 | 1 / 9 |
| Late | 12288 / 110592 | 223 / 2007 | 97 / 873 | 223 / 2007 | 96 / 864 |
| None | 12288 / 110592 | 12288 / 110592 | 12288 / 110592 | 223 / 2007 | 223 / 2007 |
| Walk | 6016 / 54144 | 6016 / 54144 | 6016 / 54144 | 350 / 3150 | 343 / 3087 |
| Global | 12288 / 122880 | 12288 / 122880 | 12288 / 122880 | 12288 / 122880 | 12288 / 122880 |
| Pass | 129 / 154 | 129 / 3202 | 129 / 3202 | 130 / 3203 | 3 / 28 |
| Reverse | 129 / 154 | 129 / 3202 | 129 / 3202 | 130 / 3203 | 4 / 53 |

In Pass, room 1 initially qualifies via all hours. Room 0 gets a pass on
batch two. Each subsequent answer still needs only that single pass read.
Meanwhile successive capacity edits keep room 1 eligible but repeatedly
invalidate its proof. Reverse swaps the order of the two writes in batch
two. For B batches and W hours, the scan reads W+B+2 cells and retrying room
1 reads B(W+1)+2. The excess survives even with a recordable 25-read row.
The hint policy accounts for this loss. Watching adds failed reuse attempts.

## General improvement and its cost

Links captures the reads of each evaluated row, including losing rows.
Store a forward key list and a reverse map from each key to its readers.
An edit detaches all links of each affected row immediately and queues it
once. This handles duplicate and restoring writes conservatively. A clean
winner still decides. Otherwise test dirty rows in FIFO order before trying
the never-tested suffix. A repeatedly edited row cannot jump ahead of an
older pending alternative. A row with unchanged reads repeats its control
flow even under indirect indexing. If evaluation exhausts both queues, every
row has a valid nondecisive result. Only Boolean answers are observable.
As in the original contract, tests must be pure, total and restricted to
canonical indexed reads. The same reasoning holds for `all` with false as
the decisive result.

All methods copy 1,632 cell references initially (1,633 for Global, 50 for
Pass and Reverse), process every write once and emit 128 answers. Walk has
256 writes and the others 128. Owners allocates one byte per row, tests
ownership 127 times (254 Walk, 128 Pass and Reverse), attempts one dirty-set
insert per ownership test except on Global, and reads and updates a flag
per evaluation. The set is discarded each batch.

Watch checks for a proof per write. Front and Late each incur 126 membership
probes, 126 hits and one nine-read log. Walk skips 112 stale hint positions
and creates 13 failed logs with 117 traced reads. Pass and Reverse each have
14 probes, zero hits and 15 installations with 375 traced reads, releasing
350 keys before teardown. None and Global never install. Each traced read
here attempts a set insertion. In Late the hint alone saves 12,065 calls
over the scan. The watch adds 126 saved calls.

Links pays a reverse lookup per write, a record allocation per evaluation,
one recording operation per read, and forward and reverse storage per
distinct row–key pair. Deleting a row visits all its links. The table shows
logical link counts, then invalidations / dirty rows left at finish. Each
invalidation enqueues once. Remaining links are released on teardown.

| Stream | Inserted | Removed | Peak live | Enqueued / pending |
|---|---:|---:|---:|---:|
| Front | 9 | 0 | 9 | 0 / 0 |
| Late | 864 | 576 | 864 | 64 / 64 |
| None | 2007 | 1143 | 864 | 127 / 0 |
| Walk | 3087 | 2223 | 864 | 247 / 0 |
| Global | 122880 | 121920 | 960 | 12192 / 0 |
| Pass | 28 | 27 | 27 | 2 / 1 |
| Reverse | 53 | 52 | 27 | 3 / 1 |

The extra memory is proportional to evaluated rows and their recorded
dependencies, potentially rows times cells. Use Owners when ownership is
known and changes are sparse. Prefer the small watch for stable witnesses.
Decline the reverse map when edits routinely affect all rows, as in Global.
A single extra saved call in Late is weak justification for 864 links.
The sparse cases justify considering dynamic dependency tracking when
predicates are costly and ownership is unavailable. Counts alone establish
no elapsed-time advantage. Both dependency tracking and incremental counts
are established techniques.

## Replay

Use CPython 3.10+ and run `python3 -B independent.py` for the standalone
demonstration. Pass the reviewed module directory as the sole argument
to add Hint and Watch. The replay interleaves implementations and checks
each Boolean as it arrives and the saved sequences after engine release.
It also checks 2,048 selector histories over both quantifiers with duplicate,
empty and bulk writes, plus zero rows and read-free predicates.
