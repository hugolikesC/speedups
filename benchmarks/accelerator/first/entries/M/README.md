# Reuse inside a first job

`run(score, post, k, payload)` processes frames in order. It returns every final value when `k` is zero and otherwise returns the best positions. No training run or earlier job supplies data.

## Keep the common path small

For apparently fresh items the two stages run through iterators. Only a repeated prefix suggests building a temporary dictionary of distinct inputs. The first suitable batch contributes 16 raw scores to a separate decision about caching `post`. These scores come from real requests and continue down the pipeline exactly once. The second stage can therefore share work even when every source key is new.

For example, 512 consecutive integers starting at zero, scored by integer division by 16, give 32 raw values. On this single batch the prefix enables reuse, so there are 512 score calls and 32 post calls. Direct evaluation at every position would call both stages 512 times.

Each nonempty frame leaves one index under its first item. An earlier answer can be returned only after comparing the entire ordered tuple and excluding intervening field changes. A collision can hide an opportunity for reuse. It cannot establish a match.

Agreement at sampled positions, a single check for a shuffle, or existing entries at both endpoints can activate a source dictionary. A plain job can seed it from the previous computed vector. A watched job traces actual reads on misses. A change removes every source registered for that field before the frame runs. An unchanged read sequence forces the same next branch by determinism. Repeated reads add the key to a set. Registrations for abandoned branches may cause extra invalidations. Both dictionaries can be dropped when too many new entries appear.

## Rank without a trained cutoff

For a narrow ranking on a large frame, take a regular sample of roughly `sqrt(n*k)` final scores. Its kth highest score is a safe floor because the sample already contains k qualifying positions. Gather every position strictly above the floor. If necessary, append only the earliest ties at the floor to reach k. A stable descending sort then favors earlier positions at every tie.

For example, with scores 0 through 1023 in order and k equal to four, the sample has 64 scores and its fourth highest is 960. The candidate sort covers 63 positions. An earlier frame can supply a tentative floor on subsequent requests. If fewer than k positions reach it, the current vector is sorted in full. Neither the sample nor the previous frame determines a winner without checking the current scores.

## Costs and limits

With ordinary hashing, mapping and invalidation cost expected linear work in the number of items, field replacements and reads, plus callback costs. Each removed registration can be charged to an earlier read. Temporary storage includes a batch vector and any distinct-key grouping. Job storage includes a frame index, the last vector, fields, active dictionaries and recorded key-field pairs. In the worst case these grow with the job. All are local to one call.

Ranking costs a linear scan plus sorting the sample and candidates, with worst case `O(n log n)`. Periodicity can put only low scores in the sample. A shifted distribution can invalidate a previous floor. Sorting an already ordered vector directly can also be economical. Repeated headers can hide new interiors, and a late onset of repeated raw scores can escape the one prefix check. Cheap callbacks can make even these small decisions expensive.

Run `python3 -B -bb check.py` for comparisons against fresh evaluation with a full position sort, including changing branches, stale thresholds, ties and large signed integers.
