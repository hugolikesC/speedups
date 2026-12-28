# Bounding failed comparisons in a cache for repeated byte sequences

An image filter smooths each interior pixel using its value and those of its two neighbors. Identical rows give identical results even across different images. Caching a filtered row can save a full pass. When unrelated rows follow, the cost of searching for matches can outweigh the savings.

## Choosing what to keep

The cache in `experiment.py` accepts sequential calls to one deterministic function with fixed settings and no side effects. Inputs must already exist as immutable byte strings. Results must be immutable, bounded in size and safe to share. A parser can reuse the positions of commas outside quoted fields in a CSV record. A planner can reuse the maximum earnings from a sequence of job offers when consecutive workdays are forbidden.

Setup allocates eight pairs of slots and four counters. Only inputs from 64 through 1,023 bytes qualify. A lookup uses length and the first, middle and last bytes to select a pair and form a tag. The cache checks both slots for object identity. Otherwise, it considers one matching tag, preferring the trial slot. Reuse requires identity or full byte equality. Tag collisions cannot change an answer.

Each pair starts empty. A miss computes the answer and writes it to the selected trial slot. A trial hit swaps the slots, protecting the confirmed entry from a stream of misses. Any hit discards a rival with the same tag. The cache retains up to 16 inputs and their results by reference. It allocates entries and releases old ones without copying key bytes.

## Limiting unsuccessful searches

After three consecutive misses, the cache skips seven eligible inputs between probes until a hit. Skipped inputs go straight to the function. This can delay discovery when repetition resumes.

A second rule limits expensive mismatches. Lengths fall into four ranges starting at 64, 128, 256 and 512 bytes. A failed comparison of length n sets the range's counter to eight times n. Each subsequent eligible input in that range reduces the counter by its length, stopping at zero. Even skipped inputs count. A positive counter blocks comparisons of distinct objects in that range.

For any interval containing B eligible bytes, failed comparisons cover at most B/8 plus 1,916 byte pairs. Count the full length even for an immediate mismatch. In each range, every failure except the last needs eight times its length in later bytes to clear the counter. No byte counts twice. The four possible final failures contribute at most 127, 255, 511 and 1,023 pairs respectively. Successful comparisons can still read entire rows.

## What the demonstration showed

For each of the three applications, direct execution made 288 calls on 288 requests. This cache made 109 calls and a 16-entry least recently used cache made 103. All three produced the same ordered answers. For image smoothing, 179 avoided calls saved 136,398 pixel reads. Discovery required 197 probes, 591 sampled bytes and equality checks covering 43,264 byte pairs. The cache admitted 18 entries and promoted four.

When repeated image rows alternated with scans, the cache made 190 calls on 320 requests against 200 for least recently used replacement. Cycling nine rows through one pair of slots reversed the outcome. The cache made all 90 calls and the alternative made nine. These observations depend on the order and distribution of inputs. Cheap functions can cost less than checking for reuse.

## Extending reuse to shifted inputs

The programs in `trial.py` try a second lookup after subtracting each input's minimum. Shifting every booking by the same amount preserves room assignments. A uniform shift in brightness preserves a local contrast mask if no values clip. On a 6 by 6 toll grid, each route moving right or down between opposite corners visits 11 cells. Restoring 11 times the minimum recovers the original cost. Independent booking schedules test the cost of normalization when few patterns recur.
