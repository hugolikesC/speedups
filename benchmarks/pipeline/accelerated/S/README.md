# Cluster deployment reports

Run `python3 -B check.py` with Python 3.10 or newer. The two synthetic reports use only the standard library. `stream.cases(seed)` returns a mapping from case name to `(names, frames, writer_factory)`. Create one writer with `writer_factory(names)` and call `writer.encode(values)` on each full tuple. Writers receive no edits or future data.

Each reply is a complete compact ASCII JSON array of label and value pairs followed by one LF. Labels are distinct Python strings, sorted by their original text before escaping. Both implementations accept plain strings, `None` and plain integers from −10¹⁸ to 10¹⁸. Booleans are outside the contract. Each string has at most 2,048 code points.

## Cluster handover

A deployment group normally runs on its preferred blue or green cluster within one region. Each region has enough spare capacity to operate on either member of the pair. A temporary hold produces `null`. A handover flips one group's preference. During maintenance, all groups assigned to the drained cluster move to its partner. Preferences can change during the drain and affect placement on recovery.

The 144 labels combine localized team names with quoted service names and a backslash. The values repeat eight destination names and `null`. In each 16-frame window one cluster drains during phases 6 through 10, counting from zero. All eight clusters take a turn.

The writer sorts and escapes labels once, then splits the layout into 24-row sections. It compares complete values for equality. An unchanged tuple returns the previous immutable reply. For a changed tuple, the writer rebuilds just the differing sections, then joins all sections. A dictionary holds at most 64 escaped scalar literals. Broad changes can require rebuilding every section.

## Replica rebalance

Forty services each request two to nine replicas spread over four clusters. The plan uses current headroom as a relative weight and doubles the weight of each service's preferred cluster. Integer shares are rounded down. Leftovers go to the largest fractional remainders, breaking ties cyclically from the preferred cluster. A drained cluster has zero weight. Demand and headroom also change between reports, so drains explain only part of the movement. The model uses no hard capacity limit across services.

The localized labels have fixed-width service and cluster IDs. All escaped labels have the same byte length and every count fits one digit. For an escaped label length of `L` including its quotes, the first digit lies at byte offset `L + 3` and each next digit is `L + 5` bytes later. The writer translates the counts to ASCII digits, fills all positions with one strided assignment and returns a fresh immutable copy. It falls back to the section writer for uneven label widths or values outside the single-digit range.

## Verification

The checker compares all bytes against a direct JSON dump, replays in reverse order and checks actual group movement. It also exercises unsorted labels, distinct strings with identical JSON escapes, section boundaries, long strings, isolated surrogates and changes between integer and general scalar values.

| Seed | Case | Labels | Frames | Changed fields | Identical consecutive replies | Total bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Handover | 144 | 128 | 340 | 49 | 1,010,224 |
| 2 | Handover | 144 | 128 | 352 | 51 | 1,009,859 |
| 1 | Rebalance | 160 | 112 | 9,296 | 0 | 806,624 |
| 2 | Rebalance | 160 | 112 | 9,180 | 0 | 806,624 |

Changes count fields whose values differ from the preceding frame. Byte totals include every reply. No study stream was timed.
