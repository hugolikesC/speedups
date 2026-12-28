# Which proofs need attention first?

A print shop keeps a board of artwork awaiting approval. After each batch of edits, the operator wants the k tickets with the earliest time to release a proof to production. Each slip gives the board slot, ticket code, current proof version and latest start minute. Smaller slots win ties. A negative minute means the job would have needed to start before the common time origin.

Each record is `(slot, ticket, version, pickup, spec)`. The opening board is in slot order from zero, with k between one and the board size. A batch replaces each affected slot at most once. A revision can keep the old production plan, change the pickup or change the print run. A new ticket can take over a slot. An empty batch reads the board.

## Estimating the start minute

The specification holds trim width and height in millimetres, copy count, one or two printed faces and a front lamination flag. Dimensions and counts are positive integers. Add 3 mm of bleed on every edge and use the better uniform orientation on a 440 by 310 mm printable area. At least one copy must fit.

Subtract the following allowances from pickup, rounding up sheets and each partial unit of work.

* Six minutes of setup
* One minute per 20 printed sheet faces
* Two minutes per stack of 100 sheets for trimming
* For lamination, four minutes plus one minute per ten sheets

These illustrative estimates cover one job at a time. The board does not schedule contention for the press.

## Two ways to maintain the board

`direct` caches estimates by specification for one run and stably sorts the current slips after each batch. Its cache can grow with the number of distinct specifications.

`integrated` uses `engine.map` with the specification as the key. Only that field affects duration. Each row supplies its own pickup, and `engine.rank` receives the negative start minute at that row's slot. The program always replaces the displayed slip, even when only the proof version changed. Equal plans can occupy multiple winning positions.

Both streams start with the same board. The local stream mostly revises existing proofs. The turnover stream replaces many tickets with custom runs. Checking keys, maintaining the ranking and rebuilding it after broad edits can cost more than the arithmetic and a fresh sort.

Run `python3 -B -S check.py` with the directory containing the supplied `speedups` package on `PYTHONPATH`.
