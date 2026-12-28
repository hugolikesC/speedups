# Dispatching print runs after a proof revision

Several runs in a print shop can use the same artwork. Each queued run follows
the latest approved proof for each side. At every update the operator needs
three run tickets, ordered by how soon work must start. A ticket must show
the current proof versions even when the order stays the same.

## Inputs and dispatch rule

Each frame pairs a tuple of releases with the full tray queue. A release is
`(master, revision, preview)` with a text name, increasing integer revision
and complete bytes. Release a master before its first use or in that same
frame. Supply at least three tickets in tray order, each given as
`(number, front, back, sheets, pickup)`. Use master names for the two faces,
`None` for an absent back, a positive sheet count and a pickup minute relative
to shift start. The reply replaces each name with `(master, revision)` on
the three selected tickets.

Each preview tile is one byte. A dot is blank, K uses black, S uses spot ink
and X prints both. The example shop uses these planning allowances.

* Each ink present on a side takes one pass. Allow four minutes of setup per
  pass plus one minute per started 40 sheets.
* Add six minutes per side with overlapping inks for registration checks.
  Add four if black and spot tile counts together exceed half the tile
  count. An X contributes to both counts.
* A back adds its own passes and allowances plus two minutes to turn the stack.

Subtract the allowances from pickup and round down to a five-minute slot.
The earliest slots go first, with ties in tray order. For example, 40 sheets
with one black tile out of four take five minutes. With pickup at minute 60,
the latest start is 55. Revising that face to three overlapping tiles and
one blank requires two passes and ten extra minutes, moving the start to 40.
This rule prioritizes individual runs without scheduling an entire shift.

## How the two operations connect

Each master has a separate `documents` stream. Tile count, black count, spot
count and overlap count add exactly at every byte boundary. The transformation
to passes and allowances runs on the combined totals, so two fragments with
black ink still require just one black pass.

Those plans become fields of a `watch` program. Each ticket reads its front
and, when needed, its back. Negating the slot lets `top(3)` select the
earliest starts. Ticket numbers do not affect the calculation. The selected
positions recover the actual ticket numbers and current front and back
revision tags from the live queue and release register.

The ordinary Python path counts tiles in each released preview, retains
unrevised plans and selects three tickets with `heapq.nlargest`. A small
imprint edit can leave most preview bytes and the whole press plan unchanged.
Fresh layouts and replacement queues offer less reuse. Each master retains
its own previous proof. Block matching, dependency tracking and ranking
maintenance can outweigh simple byte counts and selection on a small queue.

Run `python3 -B -S check.py` with the package on the Python import path.
The check covers all splits of previews up to four tiles, a hand-worked queue
and both generated streams. These counts show how often a revision changed
the plan used for ranking.

| Updates after the initial release | Seed 1 | Seed 2 |
| --- | --- | --- |
| One revised line and one replaced ticket | 2 of 15 | 1 of 15 |
| Two redrawn layouts and a fresh queue | 29 of 30 | 22 of 30 |
