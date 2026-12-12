# Tournament standings and handball displays

`cases(seed)` returns two streams of requests for fictional clubs. Untimed setup generates the fixtures, scores, queue order and fresh string IDs. Each stream has its own seeded generators. No summaries are precomputed.

## Pool standings

Twelve pools of eight teams play a single round robin. After each round, every match report and every club page requests its pool's standings. Reports and club pages form separate batches in shuffled publication order. The 14 batches contain 1,008 requests for 84 distinct panels.

An ID such as `C/4` selects pool C through round four in an immutable score book. The evaluator totals points, goals scored and goals conceded from the selected matches. A win earns three points and a draw earns one. Teams rank by points, goal difference and goals scored, then by ascending club number. Each row lists the club and those three statistics. A vertical bar separates rows. Later rounds require more matches to be tallied.

## Handball display

Six courts report in court order every three minutes over seven evenings. Each game has two 30-minute halves and a six-minute break. A request carries both club codes, both scores and the phase. The evaluator formats one fixed-width ASCII line. The clock is displayed separately, so an unchanged score and phase produce a repeated request.

Most snapshots change as play progresses. Across 161 batches and 966 requests, seeds 325741 and 918353 have 838 and 832 distinct IDs respectively. The simulation permits draws and omits overtime, corrections and missed updates.

## Reproduce

Use CPython 3.10 or later with the standard library.

~~~sh
python3 -B check.py
~~~

The checks independently reconstruct each club's record, verify pairings and display transitions, and check exact answers and types in both request orders for each seed.
