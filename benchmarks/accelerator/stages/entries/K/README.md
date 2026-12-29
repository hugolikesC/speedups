# Shelf labels for cartons of printed products

A print shop scans cartons before shelving them. Each scan contains an
eight-digit product ID, a vertical bar and a fourteen-digit carton serial.
The first six digits identify a design from 000001 to 999999. The next two
select an edition from 01 to 26. The shop prints editions as letters A to Z.
All records are assumed to be valid fixed-width ASCII.

For example, `00427102|00000000000002` becomes the inventory ID `427102`
in `prepare`. The last two decimal digits give edition 2. The label printer
uses `finish` to restore the six-digit design and print `004271-B`.
Cartons of the same product have different serials and identical shelf
labels, so a batch processor could reuse the result for each product ID.

The handwritten `fast` path copies the already padded design directly from
the scan. It converts each distinct pair of edition digits into a suffix
such as `-B` once per call. The local dictionary holds at most 26 entries
even when every product is different. Labels are assembled in scan order.
The extra lookup can cost more than direct conversion on short batches.
For a few very common products, caching complete labels could save more
work because this version builds a new string for each carton.

The generator cycles through a run of `k` consecutive catalogue entries
and increments the serial on every scan. The catalogue wraps after
999999 designs of 26 editions each, so every permitted run fits within
one cycle. The starting position depends only on the seed. A zero-length
batch produces no scans.

Run `python3 -B -bb check.py` under Python 3.10 or later.
