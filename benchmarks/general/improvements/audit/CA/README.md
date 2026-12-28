# When sharing a range copies its text

The grid planner returned the exact ordered answers in all 6,231 checked jobs, covering 58,948 views per method. The main limit was in the HTML renderer. Transforming each position once can still leave a separate copy of a long unchanged line at every position.

## A chain of previews

Request 32 nine-line previews starting at positions 0, 8, 16 and so on through 248. Consecutive previews overlap by one line. Their 288 line references cover 257 positions in one connected block. The grid renderer joins the lines with a character outside ASCII, escapes the joined string, then splits it. The separator is safe for this input contract. Splitting can still allocate new strings even where escaping changed nothing.

In the first example, 256 rows refer to the same 1,024-character status line. Row 123 starts with an ampersand and is the only line needing a replacement. It appears in only one preview. The direct renderer retained two distinct string objects, including the original status line. The grid renderer retained 257.

The table counts characters in distinct returned string objects that were absent by identity from the source. Every source and result was still alive for its count. Overlapping references to one returned object count just once.

| Input for the 257 positions | Direct | Joined grid block | Value-based block |
| --- | ---: | ---: | ---: |
| Repeated status with one changed row | 1,028 | 263,172 | 1,028 |
| Distinct unchanged lines of length 1,024 | 0 | 263,168 | 0 |
| One repeated line of 512 double quotes | 884,736 | 789,504 | 3,072 |

On the quote example, the joined block did remove the extra copies due to overlap. All 257 positions still contained the same value. Only one escaped string of length 3,072 was needed.

These are observations of string identity on the tested interpreter. The contract requires values and types, and allows either copying or sharing. Character counts exclude object headers, tuple slots, dictionary storage and temporary buffers. They do not measure peak memory or elapsed time. For U positions repeating a clean line of length L, joining alone constructs a string of U times L plus U minus one characters. A split that copies each line can retain another U times L characters while the input holds just one line.

## A local change to the renderer

The audit includes an alternative renderer for the three full-block examples. It keeps a dictionary keyed by the original line. For each new value it tests for the five escapable characters. Clean lines pass through unchanged. Other lines are escaped once. The block stores references to those results, and the same endpoint offsets recover the previews. Every output is checked against the scalar reference.

For a general job apply this operation to each covered block and release the dictionary when the block is finished. It needs one entry per distinct line value in that block. Equality and hashing can inspect long strings, and dictionary overhead can outweigh any sharing for short distinct lines. A one-entry cache for consecutive equal lines bounds this overhead on run-heavy data. The same choice arises in log normalization and unit conversion of repeated labels. Equal inputs can share a result only when the transform is pure and independent of position and view boundaries.

## Planning and correctness checks

A separate near-disjoint case permutes 256 distinct starts spaced four positions apart. All ranges have length one except the range starting at zero, which has length five. The spread sample misses this exception. The full sort discovers the one overlapping position. With sampled width one, every start becomes a separate pivot, so the group sort again receives 256 items. Rendering saves one transformation out of 260. Keeping the already sorted requests for a direct union sweep when the full separation check fails would remove the second sort.

The audit takes the original module and improved module as its two arguments. It checks complete nested types, order and saved replies after subsequent calls. The independent reference subtracts coordinates by axis, translates individual ASCII characters and computes a weighted sum with integer division for each pixel.

For each source type the test enumerates all 1,024 subsets of the ten ranges on three positions. It shifts each selection into a padded source, reverses the order and repeats alternating requests. Shifts move grid boundaries while preserving the corresponding values. Larger cases exercise widths around powers of two, late bridges and empty views. Other checks cover zero-length sources, all ASCII characters, large signed coordinates and all 256 possible grayscale division remainders. These finite checks leave larger inputs and other interpreter allocation policies open.
