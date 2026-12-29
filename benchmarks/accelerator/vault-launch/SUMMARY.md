# A 78-byte answer can take 43 milliseconds

Open `Start Here.md` in the Speedups Galaxy release, find its two headings and print the index. The entire answer fits in 78 bytes. On one Apple Silicon Mac, the median wait for that command ranged from 40.66 to 42.94 milliseconds across three scanners and two Python versions.

Now ask for all 500 Markdown files in the extracted folder. The answer grows to 103,220 bytes. Median waits run from 59.55 to 64.79 ms. The native scanner that won the [earlier in-memory test](../native-headings/RESULTS.md) finished first in some comparisons and last in others. **The full command showed no consistent advantage for Native on the extracted folder.**

## Where the clock started

The earlier experiment started with 2,003 page strings in memory. Here, a caller launches Python and waits for the final byte and process exit. The input is a different collection with some shared material. This test uses the released documentation, with no running editor or personal vault involved.

Each [command](index.py) imports its dependencies, finds the requested files, decodes the text and builds an index. It returns a JSON array in sorted filename order. Each filename comes with the levels and titles of its headings in reading order. The full answer contains 1,906 headings from 1,926,153 bytes of text. Duplicates and empty lists count.

Reference searches with a regular expression. DL uses Python string searches. Native sends the pages through a C extension in one batch. All three import the same JSON library, which loads Python's regular expression module before the scanner starts. Reference shares the cost of that import with the output code.

## Four comparisons had to pass

The [plan](PLAN.md) required Native to beat each Python control by paired median on each build. Two of four comparisons cleared that threshold. The table shows median waits and the number of rounds in which Native beat each control.

| CPython | Reference | DL | Native | Wins vs Reference | Wins vs DL |
| --- | --- | --- | --- | --- | --- |
| 3.13.18 | 59.55 ms | 62.69 ms | 64.79 ms | 3 of 12 | 6 of 12 |
| 3.15.3 | 62.71 ms | 62.57 ms | 62.13 ms | 9 of 12 | 6 of 12 |

In each round, we divided the control's time by Native's. A ratio above one favors Native. Against Reference, the median ratios were 0.97072 and 1.02332. Against DL, they were 1.00447 and 0.99128.

Look at DL on 3.13. Its median wait is shorter than Native's, yet the paired ratio slightly favors Native. Sorting twelve ratios keeps each comparison in its own round. Dividing the two median waits loses that pairing. The two central ratios were 0.99207 and 1.01686. Their average lands just above one, with six wins and six losses. That is a thin basis for choosing a scanner.

## What about the ZIP?

Reading the compressed archive directly produced the same bytes. Native took a median 64.82 ms on 3.13 and 66.96 ms on 3.15. On 3.15, Native won nine of twelve rounds against each Python scanner. On 3.13, it beat Reference eight times and split the rounds evenly with DL. For the single note, Native lost eight of twelve rounds to Reference on 3.13 and won seven of twelve on 3.15. Neither task counted toward the folder decision.

All 216 launches returned the exact expected bytes. Each task used all six scanner orders twice per build. The [measurements](RESULTS.md) include every observation in the ranges and comparisons. The clock included file access, ZIP handling when needed, serialization, output transport and shutdown. It excluded downloading the archive, preparing the extracted folder, installing the scanners and checking the answer. Operating system caches could persist.

The short note shows what even a tiny first request costs. Its time includes opening a file, scanning text and writing output. We cannot attribute all 43 milliseconds to interpreter startup. When choosing a scanner for a command-line tool, measure the complete command with the files and output your caller needs.
