# Prefix reuse under corrections and moving windows

**Verdict — niche optimization.** Keeping the first unchanged part of a
calculation works well for late edits. It throws away useful work after
early corrections. Reusing individual positions fixes much of that waste
when the calculation returns to its previous state. A small transition
cache wins decisively when the same records move to different positions.

## New application and competing methods

A synthetic log contains 48 packets. Each packet has a reset flag and
16 bytes. Start from an integer, reset to zero if flagged, then add each
byte minus 128 in sequence. Return the tuple of all 16 readings per packet,
in order, for the requested prefix. Every decode therefore performs 16
delta updates and materializes 16 readings. Input generation and consuming
the final result are common to all methods.

The reusable contract is a deterministic scan over deeply immutable input,
state and output. The initial state depends only on the configuration.
The incoming state and current row fully determine both output and next
state. Include position in the state if it matters. Equality must mean
interchangeability. Use one instance per fixed computation, sequentially.

- **Direct** regenerates every requested prefix.
- **Prefix** reproduces the earlier method. It validates rows on demand
  after each snapshot change and discards the suffix at the first mismatch.
- **Aligned** keeps the old suffix. At each position it checks the saved
  incoming state and row. Only a match allows reusing that position's output
  and outgoing state. A changed position invalidates longer answer tuples.
  Each slot needs its own incoming state because a shorter request may
  already have overwritten its predecessor.
- **Reduced** uses the same method with an optional application rule.
  At a reset packet, all incoming states are equivalent to zero.
  Such a reduction must preserve both the emitted result and the outgoing
  state. A reset that displays the previous reading would break this rule.
- **LRU** adds a least-recently-used transition table to Prefix. After a
  prefix mismatch it tries the exact pair of reduced state and packet
  anywhere in the table. It stores the output and next state together.
  Capacities of 48 and 144 entries test sensitivity to extra storage.

By induction, each validated position receives the correct incoming state.
A matching slot supplies the same transition as replay. A miss runs the
actual step. No match licenses skipping the remaining checks. The methods
validate through the requested length before returning any saved tuple.
All caches keep four answer sizes in insertion order, bypass inputs over
64 rows and retain at most one current snapshot plus the saved rows,
states and outputs. LRU also retains its transition table.

## Cold-start results

Run `python3 -B independent.py` on Python 3.10+. Counts below sum three
separate cold runs for seeds 37, 83 and 131. Each method returns the same
full ordered replies. The middle columns count decoded packets. The last
column counts references placed in final answer tuples by each cached
method. Direct packs one reference per decoded packet.

| Family | Jobs | Direct | Prefix | Aligned | Reduced | LRU 48 | LRU 144 | Cached slots |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Early corrections | 684 | 17,784 | 2,593 | 379 | 325 | 325 | 325 | 5,928 |
| Short requests between full reads | 330 | 1,584 | 451 | 328 | 325 | 451 | 325 | 792 |
| Sliding window | 684 | 17,784 | 2,736 | 2,736 | 2,736 | 468 | 468 | 5,928 |
| Last packet edited | 684 | 17,784 | 198 | 198 | 198 | 198 | 198 | 2,904 |
| Persistent drift | 57 | 2,736 | 2,736 | 2,736 | 2,736 | 2,736 | 2,736 | 2,736 |

Each seed has 19 versions per family. Normally a reset occurs every six
packets, and each version serves three rounds of sizes 6, 18, 32 and 48
in rotated order. Early corrections increment a byte in packets two
through five. Short requests use two rounds of 2, 4 and 6 on each changed
version between two full reads. The sliding window advances by six packets.
Drift removes resets and changes the first delta before each full read.

## Discovery and maintenance

For early corrections, every cache pays three initializations, 684 snapshot
identity checks, 54 configuration comparisons and 684 answer probes with
456 hits. Direct pays 684 initializations. Prefix and Reduced each inspect
216 cached sizes and evict 216 tuples totaling 5,616 slots.

| Early corrections | Row comparisons | State comparisons | Reductions | Position writes | Positions discarded or replaced |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prefix | 197 | 0 | 0 | 2,593 | 2,449 |
| Aligned | 2,411 | 2,592 | 0 | 379 | 235 |
| Reduced | 2,465 | 2,592 | 2,736 | 325 | 181 |
| LRU 48 | 197 | 0 | 2,593 | 2,593 | 2,449 |

LRU 48 additionally constructs and probes 2,593 keys, promotes 2,268 hits,
inserts 325 entries and removes 181. Reduced saves 2,268 decodes or 36,288
delta updates against Prefix. Break-even requires those savings and fewer
position rewrites to cover 2,268 extra row comparisons, 2,592 state checks,
2,736 reductions and extra retained state. These units carry different
costs. The program reports logical operations, excluding allocator behavior
and internal dictionary collision costs. No runtime conclusion follows.

A position cache survives long stretches of short reads, while the smaller
LRU loses the untouched suffix. Tripling the LRU capacity closes this gap.
When records slide, the LRU recognizes the overlapping 42 packets at their
new offsets. For late edits ordinary Prefix saves the extra state checks.
For drift all caches add maintenance without avoiding a single decode.
Use direct processing for known one-shot streams with persistent drift.
The choice depends on the source contract, with no future queries observed.

Checks also cover 9,604 ordered pairs of small requests, partial overwrites,
configuration changes, resets that report the incoming state, eviction,
oversize bypass and saved answers after engine destruction. The design
draws on checkpointed replay, transition memoization and incremental
recomputation after states converge. No novelty claim is made.
