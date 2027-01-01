# Auditing editable printer layouts

Run `python3 -B audit.py interval.py candidate.py` with the two reviewed source files. The script loads each module by path. A mismatch or an unexpected exception exits with a failure.

## Independent answers

A form preview advances the print head by a fixed number of columns or to the next tab stop. Every tab spacing divides the line width. The current column is the state. Each result records travel, token count, the sum of one-based source positions, a weighted sum of pen positions, and the first and last source marks. Marks include a Boolean tab flag.

Each token contributes its starting distance from the beginning of the scan multiplied by its one-based source position. Joining adjacent spans must add the left span's travel times the right span's source weight. Reversing the spans can change the answer. Tokens and contributions are immutable, unhashable objects that reject comparisons.

The range oracle reconstructs continuous pen coordinates and computes the report directly. For repeated tokens, the first tab may have a shorter advance. Later advances have constant length, so an arithmetic progression gives the weighted sum even at 2⁶³ − 1 visits. Each visit keeps its original source position. Neither oracle calls the scanner or join.

## Checks

| Trace | Queries | Repeats | Replacements | Clears |
| --- | ---: | ---: | ---: | ---: |
| Interactive form preview | 96 | 32 | 32 | 2 |
| Moving boundaries | 107 | 51 | 24 | 1 |
| Single column | 136 | 3 | 3 | 3 |

The preview alternates partial reads, edits and full redraws. The second trace starts a short walk, closes its cycle from another phase, then resumes the original walk. Repeated edits change the state entering otherwise untouched gaps. Edits on the edges of those gaps and 65 accumulated replacements test whether old summaries survive too long. The last trace uses nested ranges, a clipped final block and repeated reads across cache turnover.

All 490 operations per engine matched the oracle. The audit rechecked all 850 saved pairs from the two engines after later calls, including exact types and order. The checks cover selected valid histories. They cannot rule out failures with other transition graphs or window patterns. Frequent changes in the state entering a gap can also force repeated work even when the gap itself never changes.
