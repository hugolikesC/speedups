# Predicting a rejection by counting checks from either end

A file importer expects 30 numeric fields and rejects a row at field 28. The next row has six extra fields in the middle and fails at field 34. Both failures occur in the third field from the end. For the next row from this source, the importer can check that position first. If it contains a letter, the importer can reject the row immediately.

The method uses short-circuit evaluation. The caller needs one Boolean per record in input order. Every active check must pass for a record to qualify. An empty list passes. The checks must be pure, defined for every valid input and independent of evaluation order. Their outcomes can be correlated. Applications that report the first error or rely on side effects need a different contract.

## Learning a position

The policy in `experiment.py` starts with eight empty slots. An integer layout code modulo eight selects a slot. Each slot holds at most two offsets, so changing record identifiers and a growing set of layouts do not increase storage. Two layouts can share a slot. Only a rejection on current data can stop a scan early, so collisions cannot change the answer.

Lists shorter than eight use direct order. Otherwise, a slot without a prediction needs at least two ordinary scans to learn one. On rejection at the eighth check or later, save the position relative to both ends. If the next qualifying rejection agrees on one position, use that offset. If both agree, prefer the nearer end. If neither agrees, store the new pair. A pass or an earlier rejection clears it.

Probe a learned position only if it lies beyond the first check and within the current list. A rejection ends the scan and keeps the prediction. Otherwise, clear the slot and scan in order, skipping any check that already passed. This row cannot train the next prediction.

## What the bound covers

An extra call occurs only when the probe passes and the ordinary scan would have stopped before reaching it. Each such miss consumes a prediction built from two separate scans of at least eight calls each. Direct order also spends at least one call on the missed record. These groups cannot overlap. From an empty table, any prefix of the stream incurs at most one extra call per 17 direct calls. With 80 repetitions of failure positions 8, 8 and 1, the demonstration reached the limit at 1,440 calls against 1,360 in direct order.

The bound excludes bookkeeping and differences in check cost. The method assumes cheap indexing and a list that stays fixed during each scan. Building that list can dominate the work. The skipped checks must justify the cost of lookups and updates.

## Observations on synthetic records

The original demonstration compared complete ordered replies on streams of 240 records each using seed 1. In the disc clearance example, direct order made 5,334 calls across 8,568 active checks. The predictor made 2,047 calls including 175 probes, with 240 slot reads and 82 writes. An eager policy that guessed from the nearer end after one rejection beyond the first check made 4,817 calls. With numeric cells, the eager policy made 2,172 calls against 2,916 for the predictor and 8,018 in direct order.

In a separate stream, all 238 probes rejected their records. Direct order and the predictor each made 254 calls. Probing an expensive field before a cheap rejection raised the input volume from 1,016 to 974,912 bytes. Declining probes on cells longer than four bytes restored the direct input volume.

## Trying several positions

The programs in `trial.py` check parts availability for assembly runs, meeting times against pooled calendars and clearance between circular parts and fixture pins. An adverse case scatters occasional stock shortages across the list. The variant remembers up to eight positions per slot and returns to direct order after 32 consecutive records without a rejecting probe. It can repeat checks on a miss, so the original call bound does not apply.
