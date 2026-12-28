# Selecting scattered byte fields with local offsets

**Verdict — a niche optimization.** The earlier shared run list works well for long intervals. For R > 1 runs of one-byte fields with K < 256R selected rows, that method pays for discovery and then does the same work as direct filtering. A shared byte index transfers better to that case. On one file with 70,001 tokens, the new method returned all 14,592 annotation bytes with 285,894 logical byte transfers including validation. Direct filtering used 994,606. A stronger streaming competitor used just 256,456, with a separate item lookup for every output byte.

## One call, no retained state

`pick(flags, *columns)` takes plain immutable bytes. Each flag is 0 or 1 and each of the C columns contains one byte per flag, including for empty input. There must be at least one column. The tuple of packed bytes preserves column order, duplicates and selected row order. Bad types or missing columns raise `TypeError`. Wrong lengths or invalid flags raise `ValueError`. All inputs are already packed. Producing the mask, packing objects or transposing data specifically for this operation could erase the gain.

```python
from independent import pick

assert pick(bytes([1, 0, 1]), b"ABC", b"xyz") == (b"AC", b"xz")
```

The key observation is that a source window of 256 bytes is itself a translation table. If offsets 2, 5 and 200 survive, `bytes([2, 5, 200]).translate(window)` gathers the three values. Build the offsets once and reuse them across columns. The output requires no decoding or sorting.

Start a window at the first remaining selected row and take at most 256 consecutive rows. For a short last window, slide its table left to the last 256 source bytes. Increase the offsets accordingly. Only the unprocessed rows can enter the index, even when table extents overlap. Each offset stays in 0 through 255. Replacing any first covering interval with this greedy one preserves coverage of every remaining point it originally contained. Induction gives a minimum number of fixed-width tables for this pure window method.

The mixed method also checks the initial run at each step. A run of 256 or more selected rows becomes a contiguous view. A final run of any length can finish the plan. The known survivor count bounds this search. A shorter nonfinal run starts a table, which absorbs the rest of its window. Each step consumes an ordered prefix, so joined fragments contain each selected field exactly once. With exactly 256 rows, use the column directly as the table.

## Tests against the alternatives

Run `python3 -B independent.py` for all standalone methods. With the original `experiment.py` on the import path, run `python3 -B independent.py --prior` for the extra comparison. The prior method is called unchanged. The script verifies complete answers against direct integer indexing, reconstructs every selected position, checks all 1,024 subsets of ten sites around window edges, compares the pure cover with dynamic programming and rechecks saved answers after later calls.

* **Direct** applies `itertools.compress` separately to each column.
* **Indexed** builds one compact absolute position vector and uses `bytes(map(column.__getitem__, positions))`. It uses 1, 2 or 4 bytes per position on these inputs.
* **Stream** uses the local byte indices and chains mapped values directly into the output. This avoids intermediate payloads at the cost of one bound method call per result byte.
* **Tables** uses unconditional window translations. **Pick** chooses between direct filtering, compact absolute positions and mixed runs with tables.

The data are synthetic. The board selects visible cells from eight game attributes. The calendar gathers twelve routes on weekly service dates with four exceptions. The token query selects six annotation fields from a generated file. The other cases stress specific boundaries. Each number below adds the script's `checked` and `traffic` columns for one call with seed 58103. N is row count and K is survivor count.

| Case | N / K / C | Prior | Direct | Indexed | Stream | Tables | Pick |
|---|---:|---:|---:|---:|---:|---:|---:|
| board | 256 / 38 / 8 | 4,969 | 4,912 | 1,718 | 1,718 | 1,718 | 1,718 |
| calendar | 365 / 52 / 12 | 10,154 | 10,114 | 3,695 | 3,021 | 4,269 | 4,271 |
| tokens | 70,001 / 2,432 / 6 | 1,064,608 | 994,606 | 307,283 | 256,456 | 285,640 | 285,894 |
| crossing | 513 / 37 / 5 | 6,542 | 6,341 | 2,353 | 2,063 | 2,063 | 2,064 |
| bursts | 8,192 / 1,536 / 4 | 36,195 | 88,064 | 52,224 | 43,881 | 56,169 | 36,195 |
| rare | 8,192 / 32 / 5 | 99,352 | 98,464 | 25,280 | 25,120 | 25,440 | 25,280 |
| dense | 4,096 / 3,400 / 8 | 103,981 | 100,928 | 127,888 | 97,304 | 151,704 | 100,928 |
| bands | 4,096 / 3,400 / 8 | 66,530 | 100,928 | 127,888 | 97,304 | 151,704 | 100,928 |
| alternate | 8,192 / 4,096 / 3 | 86,017 | 77,824 | 81,920 | 65,568 | 90,144 | 77,824 |

On the board, eight translations replace 304 mapped lookups at equal traffic. The calendar shows a loss to both indexed competitors. Two tables require joining 624 temporary bytes. For tokens, seeds 58103, 90217 and 314159 took 1,470, 1,482 and 1,482 translations, respectively, versus 14,592 mapped lookups. Including validation, the mixed method used 285,894, 285,894 and 285,899 transfers. A translation still performs an internal lookup per emitted byte.

## Accounting and refusal rule

All policies check C columns and scan the mask twice on the tabulated inputs. No state is kept between calls. Let M = CK. After validation, direct filtering reads CN flags and CN source bytes and writes M bytes. Absolute indexing with b-byte positions costs `N + bK + (b+2)M`. Both index methods also generate candidate integer offsets, reported separately.

For the mixed plan let P count pieces, A count tables, S count stored offsets and D count mask positions including repeated probes. Traffic is `D + S + CS + 2M` plus `2CS` when joining multiple pieces. This includes writing and rereading every translated fragment. On the first token case D was 70,500. Building 245 pairs took 62,671 candidate offsets and stored 2,432 bytes. The call created 1,722 views across all columns and the mask. Only one column's pieces need to be live at once.

Every nonfinal piece consumes at least 256 rows, so P is at most `T = ceil(N/256)`. The extra probes per table cover its first run and the following gap byte, giving `D <= N + S + A`. Pick declines tables below 256 rows or with a single column. Below four survivors per possible window it uses absolute positions. Otherwise it accepts mixed processing only when `N + T + 2K + 5M < 2CN + M`, using the tighter `N + K + 3M` left side for N = 256. Since A is at most T and K is at least 4T on that branch, bulk calls are bounded by M/4. For the sparse absolute branch K is below N/32, so even eight-byte positions cost less traffic than direct filtering in this model.

## An adverse family

The dense and bands cases have identical N, K and C. Declining tables cuts random dense traffic from 151,704 to 100,928, yet misses four long runs on bands. For any positive q, repeat q blocks of 1,024 flags with 850 consecutive ones starting at offset 16. Use eight columns. The decision stays the same. Including validation, direct filtering costs 25,232q bytes. The prior search ends at 1,024q − 158 and the output has 6,800q bytes. Its total is 16,672q − 158, saving 34,398 bytes at q = 4. This loss grows linearly. Alternation also favors streaming.

Counts represent logical bytes, with mask search extents charged once per pass. They exclude internal buffer growth, object headers, integer work, metadata traffic, hardware behavior and timing. Equal byte counts do not imply equal runtime.

This combines familiar selection vectors, relative addressing, greedy interval covering, the buffer protocol and Python byte translation. No novelty or universal speed claim is intended.
