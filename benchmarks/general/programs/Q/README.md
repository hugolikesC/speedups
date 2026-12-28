# Grow a histogram one changed code at a time

A palette, a binary format and a log filter all assign values to byte codes. An edit to one code can change thousands of records. Count that code once in each immutable group, then keep just the nonzero counts. The same counts remain valid at every later setting of that code. A wider stream of changes can justify building complete histograms.

## Run

Use Python 3.10 or later. Run `python3 -B check.py` in this directory for independent full recomputation, saved replies, prefix checks and the public fixtures. The script reports structural counts for seeds 1 and 2. It derives `raw_passes` and `hist_builds` from the number of distinct changed codes. These count the optimized method's extra full byte scans and whole-index builds after initialization.

```python
from trial import direct, strong, optimized

# Two archive blocks, initially one byte per record.
job = ("archive", (b"A" * 8, b"B" * 9), bytes([1]) * 256, ((65, 2), (66, 3)))
offsets = ((0, 16, 48), (0, 32, 64), (0, 32, 80))
assert direct(job) == strong(job) == optimized(job) == offsets
```

A job is `(operation, groups, initial_table, edits)`. Groups are a tuple of raw byte strings. The table contains 256 bytes. Each edit is an ordered pair of a code and its new table value, both integers from 0 to 255. The functions return a tuple containing the initial answer and one complete answer after every edit, including repeated assignments. All state is local to the call. No method reads future edits to choose an index.

| Operation | Input meaning | Answer in order |
| --- | --- | --- |
| `image` | Nonempty tiles of indexed pixels, one grayscale value per color | A byte per tile giving its mean brightness, rounding halves up |
| `archive` | Record tags in blocks, positive byte sizes per tag | Block starts and final end offset, with eight header bytes per block and padding to a multiple of 16 |
| `services` | One event stream per service, with 0 or 1 per event class | Every (service ID, selected count) pair by decreasing count, then increasing zero-based ID |

## What gets reused

For a group, the sum of the table values at all its codes is the sum over codes of frequency times value. Replacing one value changes that total by exactly its frequency times the difference. This works for decreases, missing codes and repeated edits. A zero frequency is safe to omit. Rendering the updated totals therefore gives the same result as remapping the whole input. The groups must stay fixed. Position-dependent interactions would need another proof.

All three methods use byte translation to initialize the totals and perform the same final formatting. Even **direct** updates only the changed coefficient. It calls `bytes.count` on each group at every genuine change. **Strong** builds one `Counter` per group on the first genuine change and uses dictionary lookups thereafter.

**Optimized** scans once per newly requested code and stores its (group ID, frequency) pairs. It caches an empty column for an absent code. On the 33rd distinct changed code it drops the partial index, builds full histograms and continues like Strong. Promotion changes only the way counts are found. The maintained totals remain current.

## Cost and limits

Let N be the total input bytes, G the number of groups, U the number of genuine changes and D the number of distinct changed codes. Beyond common initialization, Direct scans UN bytes. Strong makes N histogram increments if U is positive. Optimized scans N × min(D, 32) bytes and also makes N histogram increments if D exceeds 32. The two operations have different costs. The limit of 32 is an explicit heuristic. If building the histograms costs the same as 32 column scans, discovery alone costs at most twice the cheaper of caching columns indefinitely and building immediately. This conditional comparison excludes updates, rendering, allocation and teardown.

The partial index has at most 32G pairs. Full histograms hold at most min(N, 256G) entries. An indexed update visits at most G groups. Formatting costs O(G) for images and archives and O(G log G) for ranking. The returned history can occupy O((U + 1)G) result slots plus one reference per request. Each method also uses a private 256-byte table, G running totals and a temporary translated group at startup.

`cases(seed)` generates four synthetic jobs. The image cycles four swatches across tiles with separate subpalettes. The archive revises five record sizes. The service monitor explores combinations of six filters, changing one at a time. The adverse monitor changes 80 different filters exactly once each. It pays for 32 columns that never get reused and then a full index. Small groups, dense churn or expensive output formatting can erase savings.
