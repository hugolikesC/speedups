# Reuse a ranking when changed items stay below its cutoff

Suppose the posted scores are 9, 7, 6 and 6. The first two winners are positions 0 and 1. If both sixes rise to seven, position 1 still wins the tie. If its score later drops, the new sevens must be available. This method updates their cached values even when it can reuse the old reply.

## First use

A single frame needs no change tracking. Below 32 positions it uses two direct maps. Otherwise it inspects the first 32 items and enables score caching if there are at most 24 distinct inputs. It makes the same decision independently for the post function using the actual raw scores. Distinct inputs can have identical scores. Both thresholds are heuristics and the prefix can be misleading. This path pays for a temporary raw tuple and two small sets. There are no trial evaluations.

With several frames, two local tables share final values by item and post results by raw score. A watched job checks whether any updates follow the first frame. If none do, a regular dictionary suffices for reads. All tables expire with the job.

## Changing fields

Each watched evaluation with possible future edits uses a fresh dictionary for its reads. A first read records the item in a set for that field and copies the field value. Further reads during that call are dictionary hits. The bound reader is passed only to that score call.

Before evaluating items, apply every replacement and collect the sets for fields that actually changed. Invalidate their union. A cached evaluation whose reads all agree must take the same branches because the item and every observed input are unchanged. On a miss the new call records its own dependencies even if it produces the same final value. An old registration on another field may survive a branch change. It can cause an extra miss. Removing each set when its field changes charges that work to earlier registrations.

## Repeated positions

When item tuples compare equal, a sparse edit can reuse a reply. Build a membership set or earliest-position index only on demand. If over half as many keys are invalidated as there are positions, skip this shortcut. Absent keys stay invalidated until needed. For a full reply every present affected item must retain its posted value.

For a ranking, compare each changed item's better score, old or new, with the previous last winner. A smaller score is safe. An equal score is safe only when the item's earliest position is later than the last winner. Thus no old winner moved and no other position can enter. Any inconclusive case rebuilds the value tuple. If it equals the vector last ranked, its ordering is already known. Otherwise use stable descending sort, first maximum for one winner, or successive disjoint searches for tied maxima when they fill a small requested prefix.

## Costs and limits

Comparing equal item tuples can still inspect every position. A rebuild takes linear expected table work plus callbacks and up to O(n log n) ranking work for n positions. Extra work includes scanning frame headers for fixed fields, applying edits and visiting invalidated registrations. The index needs at most n entries. Besides replies and temporary vectors, storage grows with distinct items, raw scores, fields and recorded item-field pairs across the job. The last term can reach their full cross product. These bounds assume ordinary hashing and fixed cost integer operations.

Cheap callbacks with unique inputs can favor a direct loop. A frequently changed shared field can force every evaluation to run again, and even one moving winner can require another sort. The checks compare against independent full recomputation and explicit position tie breaking, including all 729 transitions between three-field assignments over three values and seeded mixed jobs.
