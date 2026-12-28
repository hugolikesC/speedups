# Retail shelf shortfalls by replenishment priority

A store receives a complete inventory export every five minutes. The shift
lead wants the number of shelves in each priority band and the number of
units needed to refill them. Each four-byte row contains a three-byte
big-endian product code followed by one status byte. The high two bits
encode priority and the low six bits give the shortfall in units.

| Band | Stock remaining relative to the shelf target |
|---|---|
| 0 | More than half |
| 1 | Above one quarter through one half |
| 2 | Positive and at most one quarter |
| 3 | Empty |

For example, a shelf that holds 12 units and has three left contributes
one shelf and nine units to band 2. The report trusts the encoded status
and counts every row, including repeated product codes.

## Complete and partial records

`scan(data)` returns the byte length modulo four and four views. Each view
contains four pairs of shelf count and missing units in band order. For a
complete export use the first view, `scan(data)[1][0]`.

View p assumes p bytes of an unfinished row precede the input. The first
status byte then occurs at offset 3 − p and subsequent ones every four
bytes. No other fields affect the totals. A trailing row contributes
nothing until its status arrives. Every byte string has defined views,
even when a cut splits a product code.

For a left chunk of length L, `merge` adds its view p to the right chunk's
view at (p + L) modulo four. This selects exactly the same status bytes
as a scan of the concatenation. Both the alignment shifts and the counts
add associatively. The empty input is an identity.

## Snapshots and manual implementation

The generator makes 25 full snapshots over two hours for 3,600 to 4,200
shelves in product order. Targets range from 8 to 63 units. Sales favor
a popular subset. Each interval also includes up to ten refills of
shelves at or below one quarter of target.

`special()` builds byte filters for the four bands. Each call to `apply`
separates the incoming bytes into four columns and compares them exactly
with the previous columns. It reuses totals for equal columns. For changed
columns it filters by priority, counts the retained bytes and subtracts
the priority bits from their sum. This still reads the entire export.
Changing row order or length can invalidate every column. Work and retained
column storage are linear in the snapshot size. The report and merge work
have fixed size for the stated input bounds.

Run `python3 -B check.py` here with Python 3.10 or later.
