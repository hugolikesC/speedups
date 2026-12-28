# Invalidate a few live results with two byte lookups per write

For a large mutable store with a few repeatedly requested results, record
**which computations read each bucket**, using one bit per computation.
A write intersects two such bytes. A clean hit needs neither a dependency
list nor a walk through the old reads.

## Contract

`memo = Memo(store.get, compute)` evaluates `compute(read, root)` through
`memo.ask(root)`. Both roots and point addresses are nonnegative machine
integers. A lookup returns an immutable value or `None` for absence. The
computation is deterministic, total and side-effect free. Its only inputs
are the root and synchronous calls to the supplied reader. Results are
immutable, with value semantics. Calls and updates are sequential, without
reentry or changes during a computation.

Call `memo.changed(k)` for **every** possibly changed binding before the
next ask. Include deletion, insertion, ID reuse, changes to links and both
ends of a rename. Addresses may change arbitrarily. No correspondence
between old and new objects is inferred. Check the actual argument on
every hit. Keep transient delivery tags outside the computation and attach
each to its own result in request order. If a tag affects the result it
must be an input.

This suits mutation hooks or a complete change stream. With only fresh
snapshots, charge for differencing them or discard the cache. Reading a
hidden setting or iterating an untracked collection breaks the proof. For
example, inserting a missing price without notification leaves a cached
bill stale. Enumeration needs a watched membership and ordering input.

## Mechanism and proof

Four direct-mapped result slots use `root % 4`. One-off misses run directly.
A second miss for the same candidate in that slot records the computation.
If two consecutive fills of a root each lose validity before a hit, defer
six further misses for that root before trying admission again. A hit
resets this penalty. The policy uses only past observations.

Each fill gets a fresh bit among eight. On every read, including absence,
OR that bit into `table[k % 512]` and `table[512 + (k // 512) % 512]`.
On a write clear from the live mask all bits present in **both** bytes.
Even different reads setting the two bits can cause a conservative miss.

A live bit implies no key on the recorded trace was changed. By induction,
the first read has the same answer, so the next operation is the same, and
so on through branches, early exits and the returned value. Addresses that
alias can only retire extra bits. Retired bits cannot be reused until one
sweep masks them out of **both** the table and the slot owners. Otherwise
a former owner could appear valid when an unrelated fill takes its bit.

The same interface is exercised in `check.py` for ordered text substitution,
invoice pricing with product rekeying and a sparse image filter. The main
experiment follows up to 160 parent links, returning the length, total,
minimum running balance and first step reaching it.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` here on Python 3.10+.
Each replay builds the same 65,536 bindings at sparse 30-bit addresses,
applies the same writes and compares the entire ordered (tag, answer) list
to direct evaluation. Each case has 64 rounds. Pull saves exact key/value
pairs and rechecks them on demand. Push saves an exact set per result and
tests each live set on writes. Both use the same admission and slot rules.

| Case | Asks | Writes | Direct reads | Pull reads | Push reads | Mask reads | Mask hits | Notes | Probes | Sweeps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| moves | 256 | 128 | 40960 | 40960 | 1280 | 1280 | 248 | 640 | 124 | 0 |
| scatter | 256 | 128 | 40960 | 40960 | 1280 | 14240 | 167 | 6560 | 122 | 6 |
| mixed | 320 | 104 | 50144 | 50508 | 15264 | 19104 | 194 | 4480 | 102 | 4 |
| cold | 256 | 128 | 40960 | 40960 | 40960 | 40960 | 0 | 0 | 0 | 0 |
| alias | 256 | 256 | 40960 | 40960 | 1280 | 40960 | 0 | 5760 | 36 | 4 |
| dirty | 256 | 256 | 40960 | 40996 | 40960 | 40960 | 0 | 5760 | 36 | 4 |

Moves and scatter both rekey unrelated rows. Changing the address pattern
alone reduces mask hits from 248 to 167. Mixed deletes, redirects and
restores live links and adds one cold request per round. Cold changes all
roots, so tracing never starts. Alias flips bit 18 of each root to write
unrelated addresses with identical bucket pairs. Dirty rewrites every
root. In both last cases the mask method adds work and saves no reads.
Deferral skips 184 admission attempts there. Prefer direct evaluation for
such streams, or exact sets when aliasing dominates and space permits.
Large traces can saturate both banks. Once a lane occupies every bucket,
any write retires it. Roots contending for the same slot can also lose
reuse even without writes.

## Accounting and break-even

- Every cached ask checks one slot. The program prints matching-root
  validity tests, hits, deferrals and fills. The remaining misses after
  deferral each test a candidate. Each miss runs the computation once.
- Each mask note adds two byte read-modify-writes at fill time. Each write
  tests the live mask. Each active probe computes two positions, reads two
  bytes and updates one mask, independent of the number of old reads.
- Setup zeros 1,024 table bytes. A sweep checks four owners, generates a
  256-byte translation map and translates 1,024 bytes into a new table.
  After retiring the target, at most three bits remain live, so a sweep
  supplies at least five fills. Peak table and map payload is 2,304 bytes.
  Allow also Python object overhead, four result references, four roots,
  four candidates and fixed slot metadata. Result sizes are application
  dependent. No address list or per-store-row metadata is retained.
- Pull checks count as store reads and each compares one value. Push
  visits four slots per write and
  reports live set probes. Each exact note inserts or updates one entry,
  eventually released on retirement or teardown. Peak counts exact
  dependency entries only, up to 640 here. Even packed 32-bit keys alone
  for those entries would occupy 2,560 bytes. Instrumentation and output
  comparison are outside cache decisions.
- On moves the method trades 39,680 avoided reads and 248 avoided path
  evaluations for 256 slot checks, 248 validity tests, eight candidate
  checks, four fills with 640 notes, 128 notifications with 124 probes
  and setup. Count saved evaluations **excluding** their reads when
  weighting these terms. Use the cache only if saved work exceeds those
  costs plus any sweeps and change discovery. These counts imply no
  elapsed-time result.

The design draws on memoization, dynamic dependency tracking, write-side
cache invalidation, Bloom filters, bit-sliced signatures and second-touch
admission. The combination here specializes them to a fixed small number
of active results. No novelty claim is intended.
