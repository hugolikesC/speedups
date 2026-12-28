# Ranking repeated items with a few ordered scans

The first frame pays for every decision. For a new order of at least eight items, a dictionary collects distinct keys in first occurrence order. When at most half the positions have distinct keys, the program evaluates each distinct key once at most. Otherwise it computes every position directly. An unchanged order can reuse the earlier classification. These thresholds are heuristics.

## Finding winners

For a single winner, the first maximizing dictionary key gives the earliest winning position. For a small top k, up to one eighth of the frame, sort the distinct keys by final value. Visit at most three different score levels, highest first.

If just one key has a given score, search for its occurrences directly in the input tuple. Each search resumes immediately after the previous match. This can produce all k positions without building a score vector. If different keys tie, expand their final values into a single ordered vector and search that vector for the shared score. For example, when two keys tie in positions 0, 3 and 1, 2 respectively, the correct first three positions are 0, 1, 2. Visiting the keys separately would put position 3 too early.

Each scan therefore emits a whole score level in increasing position order or finishes the answer. If three levels do not suffice, discard the partial result and use a stable descending sort of all positions. Directly evaluated frames can also finish a small ranking by scanning just the maximum score. A full map returns one final value per occurrence, including duplicates.

## Successive frames

An identical order with no effective field changes can reuse the last reply. Repeated keys in consecutive compact tables can share their final results. For watched jobs with multiple frames, each such key records the set of fields it read. If none changed, determinism implies the same sequence of reads and the same result. Otherwise the calculation installs fresh reads even when its final value stays equal. An identical order with unchanged final values needs no new ranking. Single-frame jobs skip read tracking. No state survives the call.

## Costs and limits

For n positions and u distinct keys, discovery uses O(n) expected dictionary work and O(u) space. A successful compact ranking costs O(u log u + n) after callbacks. Each of the three scans examines at most n positions. The fallback costs O(n log n). Temporary storage is linear in the largest frame plus field state and recorded read sets. Field updates and read-set intersections add work. These bounds assume ordinary hash behavior and count integer operations separately from the cost of their operands.

Many unique keys can make discovery wasted work. Rare high scores spread across many levels can force both sorts. Cheap callbacks, wide read sets and frequent field changes can outweigh reuse. No argument about correctness depends on the thresholds predicting the cheaper route.
