# Checking ordered parcel routing summaries

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY`
with Python 3.10 or later. Use reviewed modules and leave assertions enabled.
A discrepancy fails the run.

Each station routes an incoming lane to an outgoing lane. A billable
station records its absolute position, both lanes and a signed charge.
A silent station can change the lane without posting a charge. The reply
includes the final lane, posting count, total charge and the first and last
eight postings in order. An empty ledger is represented by `None`.
Joining summaries adds counts and totals and trims the concatenated ends.
Rotating a lap can preserve its total while changing both ends.

The oracle visits positions literally for ranges and short repetitions.
For long repetitions it uses a fixed test graph with explicitly listed
approach lanes followed by a seven-lane rotation. The seven lane adjustments
sum to zero, so only the approach and residual steps need individual charge
adjustments. The oracle computes each requested end posting by its ordinal.
It never uses the evaluator's scan, join or cache to predict a reply.

The adversarial stream enters a cycle at lane 4, joins a previously
discovered approach at lane 8, and enters the same cycle directly at lane 2.
It exercises short jumps after discovery, hexadecimal digit carries, the
maximum count, separate cycles, cache eviction and repeated writes in a
clipped final block. The same opaque item occurs at different offsets.
Items and nonempty ledgers reject comparison, hashing and truth testing.

| Stream | Queries | Repetitions | Replacements | Clears |
|---|---:|---:|---:|---:|
| Six-lane routing | 81 | 80 | 15 | 4 |
| Cycle and eviction boundaries | 268 | 760 | 4 | 1 |
| Single lane and silent postings | 7 | 4 | 2 | 1 |

Both implementations matched all 1,227 operations per implementation.
The audit checked types and order immediately and rechecked 2,400 saved
replies after releasing the engines. These examples do not exhaust finite
graphs. For more than 128 active repetition positions, revisiting an evicted
position can require rediscovering its cycle. The checks establish neither
a bound on callback cost nor a runtime advantage.
