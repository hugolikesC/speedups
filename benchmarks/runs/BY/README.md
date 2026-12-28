# Drum counter

A simulated industrial counter tracks a 64-tooth drum. Each drive pulse
advances a fixed number of teeth in either direction. Crossing from 63 to 0
adds one turn. Crossing from 0 to 63 subtracts one. Each request starts with
a fresh turn count of zero.

`cases(seed)["drum-counter"]` returns `(spec, requests)`. The spec contains
two tables, `(nexts, costs)`, indexed by current tooth and drive symbol.
Symbols 0 through 5 move forward by 1, 2, 4, 8 and two seed-selected strides
(one of 3, 5, 7 and one of 9, 11, 13, 15). Symbols 6 through 11 reverse
the corresponding drives. The 80 requests include an empty run list, a
zero-length run followed by a wrap, and 78 jobs. Each job has 10 to 32
forward runs of 144 to 368 pulses, each with an optional reverse adjustment
of 0 to 15 pulses.

Pass `(start, ((symbol, count), ...))` to `special(spec).apply` to obtain
`(final_tooth, signed_turns)`. For example, `(1, ((0, 2), (6, 5)))` moves
two teeth forward and five backward, ending at `(62, -1)`.

## Why one division suffices

For a drum of size S, a symbol with stride d must satisfy
`s + d = nexts[s][symbol] + S * costs[s][symbol]` for every tooth s.
The specialist recovers d from row zero. Adding these identities across
pulses cancels every intermediate tooth. The starting tooth plus the sum
of `stride * count` therefore equals the final tooth plus S times the
signed turn count. Python's `divmod` gives that count and a nonnegative
tooth even for backward motion.

Construction takes O(M) time and space for M symbols. An R-run request
takes O(R + 1) arithmetic operations and a constant number of working
integers. Integer sizes grow with the accumulated displacement. The
specialist assumes the identity above and does not validate it. Slipping
gears or position-dependent charges can invalidate the result.

## Replay

From this directory run `python3 -B check.py` with Python 3.10 or newer.
The check walks both seeded workloads pulse by pulse. For huge counts it
replays one block of S pulses through the tables, verifies the drum returns
to its starting tooth, repeats the block cost arithmetically and walks the
remainder. It also checks interleaved counters and retained replies.
