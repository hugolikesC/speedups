# Which four workshop requests should be staged first?

A community workshop has four staging spaces. Each studio keeps a supply board as a text document. After each round of edits, volunteers need the four requests with the earliest dispatch windows across all boards. Several requests can supply the same booking.

A valid active line looks like this.

```text
PICK T0002 6 cloth D12 -> cutter 09:30
```

Each frame supplies the complete documents in display order. Match a full line with the exact spacing shown, a four-digit ticket number, 1 to 99 units without a leading zero, a listed material, a bin in aisles A through D at bays 01 through 16, a listed tool and a time from 09:00 through 17:59. Tool and material names are lowercase. Lines use LF separators. Notes and lines prefixed with `HOLD ` are ignored.

## Dispatch rule

A load holds 40 units of paper, 20 of card, 5 of cloth or 10 of yarn. Round the load count up. Each tool sits at bay zero.

| Tool | Aisle | Setup minutes |
|---|---|---|
| Printer | A | 3 |
| Cutter | B | 2 |
| Press | C | 4 |
| Loom | D | 5 |

Start at the bin. Each one-way trip covers the bay number plus the distance between aisle letters, at six steps per minute rounded up to whole minutes. Allow one handling minute per load and a return trip for every additional load. Subtract handling, travel and setup from the booking time.

The example needs two loads and three trips of three minutes each. With two minutes each for handling and setup, the latest start is 09:17. It belongs to the 09:15 dispatch window. Round down to five-minute windows even for starts before opening. Break ties by board order and then by character offset.

Each reply gives up to four tuples of board index, start, exclusive end and original line. Board indices start at zero. The span counts characters from the start of the current board. Repeated requests keep separate positions. This prioritizes individual requests without attempting to schedule the entire crew.

## How the operations fit together

The direct path compiles one expression, uses `finditer` and stably sorts matches by priority. The integrated path submits each frame to `search.apply` and flattens the hits in display order. Six captured strings determine the latest start. Ticket numbers, board indices and offsets stay outside the calculation so an unchanged request can move without changing its score. The `then` stage turns minutes into negative window numbers so `top(k)` prefers earlier windows. Winning positions select lines and spans from the current hits. A shorter list uses its own ranker and empty lists need no ranking.

The local stream changes a quantity or bin, inserts a request or toggles a hold on one board at a time. An identical board can reuse its search results. An edited board needs a fresh scan, but many of its requests still have the same captures. The turnover stream replaces the daily bookings. Hashing documents, constructing hits and looking up captures can dominate these short calculations, particularly when boards change frequently.

With the package importable, run `python3 -B check.py` to compare both paths with hand-calculated selections and a separate line parser.
