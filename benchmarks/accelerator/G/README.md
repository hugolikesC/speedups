# Photo caption pagination

A print editor previews a photograph and its caption at a proposed page position. Each request supplies the remaining depth of that page. Placements are independent. A frame contains all proposals for one review, in display order, including duplicates.

The ordinary stream revises a catalogue shared by several regional editions. Each edition follows the same sequence of slots with occasional local substitutions. A revision can change the space above a figure or replace a panel. The adverse stream brings in fresh submissions with longer captions and narrow columns.

## Placement rule

Each request is a nonnegative integer with four fields. Bit zero is the least significant bit.

| Bits | Meaning |
| --- | --- |
| 0–8 | Room left on the page, 0 to 504 points |
| 9–17 | Photograph height, 1 to 378 points |
| 18–22 | Caption width in columns minus 16, giving widths from 16 to 47 |
| 23–62 | One to ten word widths of 1 to 15 columns, four bits each, first word lowest, unused high bits zero |

Words stay intact. Each line takes the longest prefix that fits with a single space between words. The caption and photograph stay together. Even the largest permitted block fits on a fresh 504-point page.

`score` subtracts the photograph, a six-point gap and 12 points per caption line from the available depth. A negative score means move the block to the next page, reported as −1. Otherwise `post` returns the number of complete 12-point body lines left, with a single line reduced to zero to avoid starting a paragraph with only one line.

For example, widths 8, 7 and 3 take two lines in 16 columns. With a 120-point photograph, the block needs 150 points. Room of 149, 150, 162 and 174 points yields −1, 0, 0 and 2 respectively.

## Reuse and early exit

`special` keeps two caches for one job. An exact request can reuse the complete decision. A changed photograph or available depth can still reuse the caption line count because only the word widths and column width determine wrapping. Exact keys preserve exceptions at any position without guessing a period.

Let D be the room after the photograph and gap and L the caption line count. Integer division gives `(D - 12*L) // 12 == D // 12 - L`. The right side allows the editor to reject placements with no room for even one line. During uncached evaluation it can also stop as soon as L exceeds the budget. More words cannot restore a fit. Only complete wraps enter the caption cache.

A request can hit at most one cache. After each frame that uses caching, the editor checks the combined hit fraction. If it falls below one eighth, the next three frames skip both caches. This heuristic can miss renewed reuse or pay for fruitless lookups. It affects work only. Storage grows with the distinct requests and caption layouts admitted within a job, plus the required replies.

A general runtime could accept an explicit pure subproblem with its own input key and a proven stopping rule for the final result. It could then share an expensive intermediate across different full inputs. Inferring these rules from a few matching outputs would be unsafe.

## Checks

Run `python3 -B check.py` with Python 3.10 or later. The check compares complete replies with fresh evaluation and validates wrapping independently by minimizing line count over legal breaks. It covers every pair of word widths at all 32 column widths, every remaining page depth for four layouts, and input and output limits.

These are counts of inputs, independent of cache admission.

| Seed | Stream | Placements | Distinct requests | Distinct caption layouts |
| --- | --- | --- | --- | --- |
| 1 | Ordinary | 4,080 | 63 | 33 |
| 1 | Adverse | 4,904 | 4,904 | 4,904 |
| 2 | Ordinary | 6,336 | 70 | 35 |
| 2 | Adverse | 5,127 | 5,127 | 5,127 |
