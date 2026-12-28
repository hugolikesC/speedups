# Reserving warehouse retrieval slots

A picking desk previews the service allowance for each requested tote.
A crane leaves the aisle port, retrieves one tote and returns to the port.
Horizontal travel and lifting can proceed together. Each line describes
an independent trip. Repeated bin numbers retain separate positions.
The preview excludes queue delays, multi-stop trips and stock allocation.

## Inputs and replies

A bin number is an integer from 0 through 28,799. From slowest to fastest
varying coordinate, the rack has 12 aisles, 20 levels, 60 bays and two
faces. All coordinates start at zero. The address is
`2 × ((aisle × 20 + level) × 60 + bay) + face`.
Opposite faces have equal travel and transfer allowances.

The synthetic planning rules below use tenths of a second. The horizontal
and lift formulas use one-based positions `x = bay + 1` and `y = level + 1`.

| Aisles | Equipment | Horizontal | Lift | Combined transfer |
| --- | --- | ---: | ---: | ---: |
| 0–7 | Standard | 8 + 5x | 12 + 10y | 60 |
| 8–11 | Carton | 12 + 8x | 16 + 14y | 100 |

`score` adds the transfer allowance to twice the larger travel allowance.
`post` rounds up to whole five-second slots. For bin 19,220 the carton
crane needs 100 ticks horizontally and 30 vertically. The round trip with
transfer is 300 ticks, exactly six slots. Bin 19,222 needs seven slots.
Every frame returns all slot counts in request order. There are no
external settings or changes to apply.

## Traffic

The ordinary desk monitors a standing panel of 144–192 picks. Regular
supplies cluster near the ports. Four quiet refreshes at a time may
repeat the panel, redirect a line or replace up to six completed picks.
Between these periods the desk briefly shows one or two unrelated carton
orders of 72–136 picks. Returning to the standing panel preserves its
unfinished work.

The adverse stream models a busy desk reviewing nine successive waves.
Each has two views of regular stock spread across the aisles. Roughly a
third to two thirds of its picks turn over between views. Two fresh
carton panels of 128–208 picks separate consecutive waves. Fewer bin
numbers recur and the desk rarely sees an identical panel again.

## The shortcut

For one equipment type define `f(t)` as the slot count for transfer plus
twice `t`. Since `f` is nondecreasing, `f(max(x, y)) = max(f(x), f(y))`.
The specialist computes only 60 horizontal and 20 vertical slot counts
per type. As the lift requirement increases, it dominates an expanding
prefix of the horizontal counts. A single moving boundary finds that
prefix. The rest of each level uses the unchanged horizontal counts.
Duplicating faces and repeating identical aisle layouts gives a 28,800-byte
lookup table built within the call.

A lookup gathers one value per position. The first bin selects one of
two recent panels to compare against. Only equality of the full ordered
tuple permits reusing a saved reply. This can retain a standing queue
through a carton interruption and also handles mixed panels.

A general runtime could apply this rule when it knows a transform is
monotone, a reduction takes a maximum and the input coordinates have
small fixed domains. It must account for table construction and copying.
A large sparse address space or a short job can favor direct calculation.
Changing equipment settings would require invalidating the affected rows.

Run `python3 -B check.py` with Python 3.10 or later. Checks compare fresh
per-item evaluation with all returned tuples for two seeds, a hand-worked
panel and every valid bin address.
