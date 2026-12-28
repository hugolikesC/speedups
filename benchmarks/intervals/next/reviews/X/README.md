# Checking deferred interval repairs and repeated actions

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` after
reviewing both modules for safe import. The script sends the same ordered
operations to both engines. Independent oracles check complete answers
immediately and again after later operations and engine release. A mismatch
raises an exception with the stream, operation number and inputs.

## Ordinary orders

A packing line fills cartons of eight units. A zero line seals a partial
carton. A report contains the outgoing fill, units packed, cartons closed,
and the first and last three log records. Each record preserves the absolute
position, quantity, incoming fill and a Boolean seal flag. The range oracle
packs individual units. For repetitions it derives the fill at each sampled
visit by arithmetic, including counts through 2⁶³ − 1. The trace revisits
edited positions and exceeds both 64-entry repetition cache thresholds.

## Adversarial overrides

The first populated rule in priority order wins, including a rule with value
zero. The reducer can return the same winning object after a hidden rule
changes. Repair may stop early, but the changed children must still be
available when later edits remove the winner. The trace exposes successive
hidden rules after multiple deferred edits. It includes a short final block,
an unaffected cached query before repair, repeated writes to one position,
a broad replacement and a cache clear.

Both workloads use immutable unhashable objects that reject equality and
truth tests. The checker compares their contents separately and distinguishes
integers from Booleans.

| Stream | Queries | Repeats | Replacement batches | Clears | Writes |
| --- | --- | --- | --- | --- | --- |
| Cartons | 99 | 193 | 27 | 2 | 74 |
| Overrides | 87 | 3 | 10 | 1 | 157 |

Both engines agreed with the oracles on these 422 operations per engine.
The audit rechecked 764 saved replies across both engines. These traces use
width four and one or eight states. They do not exhaust possible transitions
or exercise the large stateful tree retirement threshold.
