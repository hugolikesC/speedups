# Print shop proof release and sheet staging

A shop prints short runs on one stock. At each refresh the operator needs
a slip for each queue slot, the total sheets to stage and how many sealed
packs to open. Every frame is a snapshot. The plan consumes no stock and
a revised proof can put a previously approved job on hold.

Each frame contains a loose sheet count and an ordered tuple of byte
tickets. Each ticket has one job line among any other notes.

```text
JOB J105 proof=v3 signed=v3 copies=101 up=4
```

The signed version must match the current proof exactly. A dash means no
approval. Four copies per sheet require 26 production sheets for this job,
plus two setup sheets. With 27 loose sheets the reply for this single job
is `(28, 1, b'J105 v3 PRINT 28')`. Packs hold 250 sheets. If only v2 was
signed, the reply is `(0, 0, b'J105 v3 HOLD signed=v2')`.

## Two ways to prepare the plan

The direct path searches each ticket with a compiled bytes expression and
skips sheet arithmetic for held jobs. The integrated path uses
`engine.search` on the complete tickets. Repeated documents can reuse
their captures. Changed captures and the latest bin count feed one
`engine.graph` update. Each slot computes the rounded sheet count, applies
the approval rule and produces a slip. The released counts also feed the
total and pack calculation. A quantity edit can leave the rounded count
unchanged, allowing later calculations to reuse their values.

The queue has a fixed positive number of slots over a nonempty stream.
Jobs may move or replace completed jobs. Job numbers use decimal digits
after J. Versions, quantities and copies per sheet use canonical positive
decimal numbers. The loose count is nonnegative and calculations fit
signed 64-bit integers. Both paths assume valid tickets.

Each generated stream has 24 snapshots of 32 tickets. Local refreshes
change one to three tickets. Turnover changes 16 to 27. Graph setup,
materializing matches, comparing captures and summing many changed runs
can outweigh the saved work.

With the package importable, run `python3 -B check.py` for worked boundary
cases, an independent line parser and both generated streams in five
accelerator configurations.
