# Delivery ETA signs

A distribution hub publishes a complete arrival display at every refresh.
Each row shows a pickup location, a countdown in whole minutes and a status
code. The two displays have different reasons to refresh.

- **Route carousel** cycles through six pages of three fixed routes, advancing
  every 15 seconds. The same three lines show different locations on every
  refresh. The display receives 160 snapshots of nine fields each.
- **Dock wall** shows all 60 receiving bays every five seconds. A dispatch
  update can revise a single arrival between minute ticks. Many countdowns
  change together on a tick. After a delivery spends three minutes at a bay,
  that bay can take a new assignment. There are 144 snapshots of 180 fields.

A temporary hold shows `HOLD` with a null countdown. On arrival the display
shows `AT_DOCK` and zero. A countdown from one through five shows `DUE`.
For longer waits the latest estimate determines `DELAYED` or `EN_ROUTE`.
All locations and dispatch events are generated locally.

## Calling the writers

```python
from stream import cases

names, frames, writer_factory = cases(1)["dock-wall"]
writer = writer_factory(names)
for values in frames:
    reply = writer.encode(values)
```

The second key is `route-carousel`. Each call receives a full tuple in the
same order as the distinct labels. It returns immutable ASCII bytes containing
a compact JSON array of label and value pairs sorted by the original label,
followed by one line feed. Both writers accept arbitrary label order and
plain string, integer or `None` values. Strings have at most 2,048 Unicode
code points. Integers range from `-10**18` through `10**18`, excluding booleans.
The panel requires exactly nine labels. The wall accepts 4 to 800.

The constructor sorts the labels once, quotes them with the standard JSON
encoder and prepares the fixed punctuation. The generated labels are already
in order, so the usual path skips reordering the values. Each writer keeps
a private table of up to 256 scalar spellings, clearing it on overflow.

The panel fills its three lines directly on each call. The wall groups
18 consecutive fields into a bank of six bays. It compares each bank with
its last tuple and rebuilds only changed banks. It then joins the complete
byte strings. On an identical snapshot it can return the last immutable
reply immediately. Storage covers the fixed layout, the current snapshot,
the latest encoded banks and reply, and the bounded token table.

## Verification

Run `python3 -B check.py` with Python 3.10 or later. The check compares every
reply byte for byte with `json.dumps` on the sorted pairs. It also reverses
label order, replays frames backwards and tests cache eviction, partial banks,
integer limits, control characters, lone surrogates and distinct labels that
have the same escaped spelling.

| Display | Seed | Cells changed between snapshots | Repeated snapshots | Total reply bytes |
| --- | ---: | ---: | ---: | ---: |
| Route carousel | 1 | 1,258 / 1,431 | 0 | 42,795 |
| Route carousel | 2 | 1,237 / 1,431 | 0 | 42,753 |
| Dock wall | 1 | 817 / 25,740 | 38 | 741,040 |
| Dock wall | 2 | 799 / 25,740 | 42 | 740,555 |

Each comparison uses the immediately preceding snapshot. The counts describe
synthetic input changes and output sizes. A change in every bank can force
the wall to rebuild all of them, and copying the final bytes still costs
work proportional to the reply size. These counts give no runtime estimate.
