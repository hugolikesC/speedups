# Filtering byte groups on demand for repeated table edits

Imagine changing the brightness of color A in two thumbnail tiles. Only the number of A pixels in each tile matters. The same observation applies to a weight adjustment for a component in fixed packing lists, where each component has a byte code. The technique requires additive effects and immutable groups. It cannot account for interactions between adjacent items.

```python
from improved import improved

job = ("image", (b"AABB", b"ABB"), bytes(256), ((65, 255),))
assert improved(job) == (bytes(2), bytes((128, 85)))
```

The first tile reaches 127.5 and rounds upward. The second reaches 85. The function returns the initial reply and a complete reply after each edit, including repeated assignments. It reads edits in order and retains no state between calls.

## Reuse the search for neighboring codes

The growing histogram method caches frequency columns and switches to full histograms on the 33rd distinct change. The packed updates method keeps one integer per column and searches all the input bytes for each new code. This implementation borrows packed updates and adds lazy radix partitioning between those two choices.

For each code, a column records how often it appears in each group. For the first eight uncached requests, count directly. On a later miss, keep only the 32-code band containing the requested code, separately for every group. Save the filtered byte strings. For example, the first search in the band containing 65 also prepares shorter inputs for codes 64 through 95. After four searches within a band, filter it further into eight-code subsets as needed. Skip subdivision when the average input to that level is shorter than 256 bytes. All thresholds are heuristics.

Deleting codes outside a range preserves every count inside it. Each filter keeps group boundaries intact. If a table entry changes by a signed amount, multiplying its column by that amount gives exactly the change to the group sums. The column remains valid after every edit. A zero column also stays valid.

## Preparing totals and rendering replies

For a constant initial table, the lengths alone determine the totals. A single exceptional entry requires just one frequency column, which stays cached. Otherwise the code translates bytes and sums bounded chunks with the low word of `adler32` initialized to zero, as in packed updates. A chunk sum of at most 65520 cannot wrap modulo 65521. For large values, splitting the table into low and high nibbles allows 4368 entries per chunk. Recombine the two sums with weights 1 and 16. This pays for two translations. Ordinary summation or binary counting works without zlib.

The integer representation has one fixed-width field per group. The fields can include a constant bias and a group-specific multiplier. Both preserve the linear update because the bias stays fixed and the column uses the same multiplier as the initial sum. All final field values fit, so the updated integer is their unique packed representation, including after a decrease.

* **Images** store the rounded numerator already scaled for byte extraction, even for unequal tile lengths. Let d be a positive tile length and x the sum plus floor(d/2). Let M be the place value of the field's high byte. Choose M divisible by d for power-of-two lengths. Otherwise require M greater than d times the maximum x. Use the multiplier ceil(M/d). Dividing the scaled x by M introduces an upward error strictly below 1/d, or zero for exact division. The next integer above x/d is at least 1/d away. The high byte therefore equals floor(x/d), at most 255. Each render extracts one byte per field. The packed rival divides each unequal tile separately on each render.
* **Archives** store 23 extra units per field. Clearing the four low bits accounts for the eight-byte header and alignment. If the masked word is unchanged the previous offsets remain exact. Small arrays use the packed rival's multiplication by a word of ones. Above 64 blocks, adding a shifted copy repeatedly doubles each partial prefix span. The shift doubles each round until every prefix is complete. Each field fits the sum of all biased sizes.
* **Services** require binary table values. A toggle adds or subtracts one column. Counts fit the longest group length. Stable descending sorting of pairs in increasing service order resolves ties. Returning every pair can dominate the work.

## Work and limits

Let N be total bytes and G the group count. With an average group size of at least 256, initial searches and first-level filtering together read at most 16N bytes after initialization. A large band of size m costs at most 4m for direct counts, 4m for building its children and 8m for counts in children. A small band costs at most 32m. If S bytes belong to small bands, the combined bound is 32N + 16S. Shorter inputs bypass filtering and can cost up to 256N. With a fixed alphabet these are constant-factor bounds.

The following counts model input bytes passed to counting and filtering after initialization, including each filter build. They exclude copies, deletion-table setup, arithmetic, allocation, rendering and release. They do not measure elapsed time.

| Stream | Packed rival counts | Proposed counts | Filter reads | Proposed total |
|---|---:|---:|---:|---:|
| 80 single-use changes, seed 1 | 491520 | 104435 | 49152 | 153587 |
| 80 single-use changes, seed 2 | 491520 | 104340 | 49152 | 153492 |
| All 256 codes and undo | 393216 | 59392 | 12288 | 71680 |
| Concentrated band | 40960 | 19456 | 5120 | 24576 |
| Just below subdivision cutoff | 20480 | 20416 | 512 | 20928 |

For the 80-change jobs the growing histogram method reads 196608 bytes for counts and performs 6144 histogram increments. An immediate histogram needs only those 6144 increments before lookups. These operations have different costs. On the other three generated streams, four to six distinct edits leave discovery volume identical to the packed rival. The cutoff loss occurs when 255 of each group's 256 bytes fall in one band. Filtering removes little and the remaining band misses subdivision by one byte per group.

Filtered payloads occupy at most 2N extra bytes plus up to 40 sets of G string references and associated objects. There are at most 256 packed columns. Processing a packed integer still costs work proportional to its length or more. Long archive prefixes take logarithmically many full-word operations, service sorting takes up to O(G log G) comparisons and saved histories can require G entries per reply. Sparse edits, short jobs, expensive deletion passes and frequent ranking output can erase any gain.

Run `python3 -B check.py trial.py competitor.py` with trusted source files. The checks compare all five methods with full recomputation, including retained replies, exact types, reversals, rounding and padding boundaries, ties and the adverse examples above.
