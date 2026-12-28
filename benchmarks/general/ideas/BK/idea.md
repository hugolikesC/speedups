# Use a packed scan result as its own edit checkpoints

A program that emits its complete running state can reuse the result itself.
Keep input and result in two byte columns with the **same movable gap**.
A nearby insertion then leaves most pairs in place. If the new running state
matches the old one at an aligned boundary, computation can stop there.

## Contract and replay

`Repair(step, initial, data, capacity)` accepts immutable bytes and a pure,
fixed transition from two byte values to one. Starting at `initial`, each
token updates the state, and the updated state is the output byte for that
token. `snapshot()` returns the entire output as immutable bytes.
`edit(a, b, data)` replaces the current half-open interval [a,b) and returns
a fresh full snapshot. Supply valid bounds, stay within capacity and use
sequential calls. Old answers stay valid. For example, with `smooth` and
initial state 0, input [8,8,0] produces [4,6,3]. Inserting 0 at index 1
produces [4,2,5,2].

Run `python3 -B experiment.py` on CPython 3.10+ with assertions enabled.
All four implementations check every complete answer and the logical input
against independent contiguous splicing and a fresh left-to-right scan.
Tests cover duplicates, operations that change under reversal, overlapping
moves in both directions, edits across the gap, empty/full buffers, retained
answers and matches around probe boundaries.

## Why shifted reuse works

1. Save the states just before a and b. At position zero use the initial state.
2. For a length change, slide only the surviving interval between the old
   gap and the edit, moving both columns together. Deleted tokens need no
   move. Place the gap after the inserted bytes. Equal-length patches leave
   the gap alone, even across it.
3. Run the inserted bytes from the saved state at a. The remaining input
   begins at the old b, now at a plus the insertion length. Compare against
   the saved state at b. If unequal, repair that suffix in groups of
   1, 4, 16, 64, ... bytes, clipping groups at physical span ends. Before
   each overwrite save the old last state of that group and compare after it.
4. At any match, induction on the identical remaining tokens gives identical
   remaining output. Skipping an earlier match only repeats work. No sorting,
   deduplication, absolute indices or value-based record matching is involved.

Hidden state invalidates this rule. For example, if a renderer also alternates
row colors by absolute parity, an insertion can flip the whole suffix despite
a matching visible byte. Include parity in the checkpoint or rescan. A lossy
display of a higher-precision accumulator has the same problem.

## Accounting and limits

Each engine owns two capacity-sized bytearrays, no per-token record objects
or separate checkpoint table. A snapshot needs one more byte per live token.
The Python loop and callback may still create temporary objects. The direct
baseline also uses packed storage and keeps the unaffected prefix.

Let m be the old suffix length, k the inserted length, r the repaired suffix
length and d the number of surviving tokens physically slid per column.
The combined method calls step k+r times, moves 2d bytes and uses at most
O(1 + log(1+r)) state comparisons. The dense baseline calls step k+m times
and moves m raw bytes on size changes, zero otherwise. Both write k input
bytes and export every live byte. Thus the gap method writes fewer bytes
exactly when 2d is less than the dense move count plus m-r. Actual benefit
also depends on callback cost, extra reads, view creation and scan setup.
The full export keeps end-to-end work at least linear in output length.

Counts cover explicit payload destinations. Each call reads one token and
writes one state. A move counts the destination length of a contiguous
memoryview assignment, including overlaps. Exports join two views. Reads
equal writes minus buffer initialization plus the reported seed and group-end
reads. Probes count state comparisons. Interpreter internals, hardware traffic,
test oracles and synthetic data generation are outside these counts.

## Reproducible examples

Each method starts with 4,096 tokens and capacity 4,160. Setup per case
writes 8,320 zero bytes, 4,096 tokens, 4,096 states and a 4,096-byte snapshot.
The table excludes setup and includes all 64 full exports per case.
The two controls use repair with a fixed gap at the end, or a moving gap
with unconditional suffix rescan. The latter omits moves of obsolete states.

| Input and edits | Dense calls | Combined calls | Dense writes | Fixed gap + repair | Moving gap + rescan | Combined writes |
|---|---:|---:|---:|---:|---:|---:|
| Quoted text and comments | 196639 | 449 | 606295 | 557505 | 463563 | 270997 |
| Capacity-limited inventory | 196639 | 394 | 606295 | 557450 | 463563 | 270942 |
| Integer signal smoothing | 196639 | 1740 | 606295 | 558796 | 463563 | 272288 |
| Alternating ends | 131120 | 131120 | 524448 | 655536 | 786592 | 917680 |
| No convergence | 262144 | 262144 | 524352 | 524352 | 524352 | 524352 |

The first three use the same clustered edit positions, with 48 size changes.
Dense moves 147,400 raw bytes. Combined moves 4,146 raw and 4,146 state
bytes, writes 96 inserted bytes and exports 262,160 bytes in each case.
The applications respectively emit lexical modes, stock levels after signed
transactions, and filtered samples rounded down after each average.

For edits alternating between the ends of a neutral stock log, moving the
gap copies 262,160 bytes **per column**. For repeated first-token corrections
without saturation, every downstream state changes. Equal-length edits skip
all moves, but repair still adds 512 comparisons. Prefer dense storage for
known dispersed edits with long-lasting effects. The experiment uses no
future edits to choose a method and makes no timing claim.

Gap buffers are familiar from text editors such as Emacs. Incremental lexers
and dataflow solvers also stop propagation when boundary state stabilizes.
This exercise combines those existing techniques with packed output as the
checkpoint column and geometric probing. No novelty claim is made.
