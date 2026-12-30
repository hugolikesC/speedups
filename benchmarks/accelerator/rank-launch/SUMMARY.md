# How much faster can one command return the right rows?

A [print shop](inputs/DK.json) needs the next job in a queue of 32,768. The earliest pickup slot wins. Only the 512 jobs in that slot need a tiebreak. How much time does that save once a program has to start, read the file and send back an answer?

On one Apple Silicon Mac, the standalone program **Sortfile** beat the fastest fixed Python command on all 15 files in both sessions. To see how much of that lead came from the algorithm, we also ran two sorting strategies in the same program.

## What the clock included

The [plan](PLAN.md) specified 15 synthetic files of 32,768 rows each. Six requests asked for every row. Nine asked for a short list of 1 to 500 rows. Each row held an integer, a pair of strings in JSON and an identifier. The program sorted by integer, then by the label (the first string) using Python’s rules for ignoring case. Equal keys kept their input order. Even the spelling of a Unicode escape had to survive in the output.

Every request started a fresh process. The clock ran from just before launch through imports, reading, sorting, writing, collecting the output and waiting for exit. Files were freshly written and could still be in memory. Building, installation and checking answers happened outside the clock. All 5,292 launches in the [first session](RESULTS.md) and 1,540 in the [repeat](REPEAT.md), including 40 separate startup checks, returned the expected bytes.

We took each command’s median time on each file and added the 15 medians. Each median used 18 launches in the first session and 10 in the repeat. A fixed choice means using one command across all files. Results give CPython 3.13.18 first and 3.15.3 second. Each ratio divides the comparison time by the new time.

## The general method missed its target

**Native** takes two functions that tell it how to read the keys. Inline, the fastest of four conventional Python approaches, groups rows by reading the integer directly in a loop. Both can skip labels. Native won nine files on 3.13 and ten on 3.15. Its overall gains of **1.0420× and 1.0466×** fell short of the 1.10× target on both builds.

## How much came from the algorithm?

Across seven Python commands, File was fastest. It passes the file bytes straight to a compiled extension. Sortfile ran without Python and beat File by **2.7250× and 2.5049×**. Could lighter Python startup close the gap? The [repeat](REPEAT-PLAN.md) used the same 15 files in reverse order. LeanFile used the same extension with a short inline command and skipped Python’s usual site initialization. It led the three Python choices. Sortfile still won by **2.6986× and 2.4443×**, clearing the 1.50× target.

The [Sortfile executable](executable/README.md) also runs as EagerCLI. It converts every label for comparison and sorts every row. Sortfile keeps all rows tied at the cutoff, converts labels only for ties that matter and can select just the winners in the last group. Its gains over EagerCLI were **1.1367× and 1.1339×** initially and **1.1413× and 1.1567×** on repeat. All four cleared 1.10×.

On the 3.13 repeat, the print shop got its answer in 12.86 ms with Sortfile and 17.18 ms with EagerCLI. The nine short lists accounted for 30.11 ms of the 33.20 ms saved. In [factory readings](inputs/DG.json), all integers tied and every row was needed. Sortfile lost the first 3.13 comparison, taking 27.28 ms against 25.32 ms.

## One more talk can double the booking checks

[CV suggested](../ties/updates/CV.json) a separate staffing test with 4,096 talks ranked by room and then by demand. Demand includes bookings and the waiting list. Each room had 512 talks. For 409 or 512 results, Native parsed all 512 booking records in the first room. At 513 it also had to find the most popular talk among all 512 in the next room. Native’s medians over 12 launches each on 3.13 were 42.59, 41.32 and 41.99 ms. These warm-file measurements tell us little about a cold disk or a different machine.
