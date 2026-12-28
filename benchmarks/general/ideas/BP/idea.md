# When to fold a shared transformation into several outputs

A stream of new buffers can reuse a transformation even if no buffer ever
repeats. Compile the shared part first. Pushing it into every output has a
separate, higher cost because the direct implementation already shares one
intermediate among those outputs.

## Contract

Construct `Direct(path, outputs)` or `Plan(path, outputs)` once per fixed
pipeline. Each argument is a tuple of 1–64 immutable 256-byte tables. Call
`apply(data)` sequentially with plain bytes. Each table maps one input byte to
one output byte by indexing. Apply all p path tables left to right, then
independently apply each of the k output tables to the common result. Return
a tuple of bytes in the supplied order, preserving duplicates and positions.
Empty input yields k empty buffers. Inputs must be valid. Object identity is
unspecified. Deletions, variable-length encoding, contextual rules and
stateful effects fall outside this contract.

For tables f and g, `f.translate(g)[i] == g[f[i]]`. Thus a single 256-byte
translation replaces two consecutive stages exactly for every possible
input. This identity also proves correctness when a composed table replaces
the first stage of the next composition. It works for noninvertible maps.

## Two decisions

Let N be cumulative input bytes, including the current call. Before
processing that call, the plan makes any newly affordable changes.

1. When N exceeds 256, replace p common tables with one, using p−1 table
   translations. This saves p−1 payload passes per subsequent buffer,
   including the crossing buffer.
2. When N exceeds 256k, translate the folded table through each of the k
   output tables and discard the common path. This saves one more pass.
   Folding only some outputs would still leave the common pass.

Both changes can happen on the first call. The caller supplies the shared
path explicitly. Discovery uses no content comparisons, hashes or per-input
cache keys. Both constructors check two tuple sizes. The plan adds two
integer slots. Each nonempty call tests the path. Only while a path remains
does it add the input length and check thresholds. Once folded into the
outputs, the hot loop is `tuple(map(data.translate, outputs))` with no
Python iteration over bytes or outputs. Empty calls bypass both methods.

The plan holds at most 128 tables (32 KiB of table data) plus tuple and
object overhead. Compilation temporarily adds at most k+2 tables. The stored
counter never exceeds 16,384. No payload survives in the plan. For n input
bytes, both methods return kn logical bytes and may use O(n) intermediate
space beyond the results.

## Crossover in work units

Count receiver bytes passed to `bytes.translate`, including table compilation.
Direct uses (p+k)N. Folding only the path at setup uses 256(p−1)+(k+1)N.
Folding everything at setup uses 256(p−1+k)+kN. The minimum of these three
with hindsight is

    kN + (p−1) min(N, 256) + min(N, 256k).

For each decision the online plan pays at most the purchase cost in previous
passes, then buys once. If it never buys, it pays exactly the corresponding
minimum. Thus the online total above kN is at most twice the last two terms
combined. This bound concerns receiver bytes only.

Built-ins have fixed costs too. If a call costs the equivalent of L byte
visits, the same three setup alternatives cross when N + LQ exceeds
256 + L for path folding and k(256 + L) for full folding, where Q counts
nonempty calls. For measured work counts D and A in bytes and C and F in
calls, direct and adaptive respectively, the plan wins in that model only
if (D−A) + L(C−F) exceeds its net extra Python and allocation overhead in the
same units. No value for L is assumed. The implementation uses the byte
thresholds. Keep Direct for known short streams or constantly changing
pipelines.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory
with Python 3.10+. The demonstration compares full ordered results on plain
bytes, then uses a test-only bytes subclass to count translation calls and
receiver lengths. Entries below are calls / bytes. Add payload and build for
the plan total. Checks count active volume decisions.

| Case | p,k | Input sizes | Direct | Payload | Build | Checks |
|---|---|---|---|---|---|---|
| Sensor image to color planes | 3,3 | 8 × 4096 | 48 / 196608 | 24 / 98304 | 5 / 1280 | 1 |
| ASCII keys and token classes | 2,2 | 64 × 32 | 256 / 8192 | 152 / 4864 | 3 / 768 | 17 |
| Event routing and policy fields | 1,4 | 32 × 128 | 160 / 20480 | 136 / 17408 | 4 / 1024 | 9 |
| Cold | 2,2 | 32 × 8 | 128 / 1024 | 128 / 1024 | 0 / 0 | 32 |
| Stop after path fold | 3,3 | 256 + 1 | 12 / 1542 | 10 / 1540 | 2 / 512 | 2 |
| Stop after output fold | 1,4 | 1024 + 1 | 10 / 5125 | 9 / 5124 | 4 / 1024 | 2 |
| Thin margin | 1,4 | 1 × 1025 | 5 / 5125 | 4 / 4100 | 4 / 1024 | 1 |
| Single-byte inputs | 1,1 | 512 × 1 | 1024 / 1024 | 768 / 768 | 1 / 256 | 257 |
| Stop after two calls | 1,1 | 256 + 1 | 4 / 514 | 3 / 513 | 1 / 256 | 2 |

The thin margin saves one byte while adding three calls. Stopping just after
a threshold can cost substantially more than direct replay. The cold case
avoids compilation but still pays for 32 decisions. Each method also builds
one result tuple per call. Python path-loop iterations equal payload calls
minus kQ, with p−1 additional composition iterations if the path folds.
Receiver lengths exclude table-argument reads and do not measure physical
copies, allocator behavior or elapsed time.

The separate check uses explicit indexing, covers all 400 short pipelines
over four lifted two-value maps, exercises maximum dimensions and interleaved
instances, and checks 128 accounting cases.

## Prior work

This combines familiar lookup-table composition, pointwise map fusion,
common subexpression reuse and the online ski-rental threshold rule.
The useful distinction here is pricing the last shared pass separately
from the earlier passes. No novelty or elapsed-time claim is intended.
