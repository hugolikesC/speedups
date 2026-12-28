# Outbound depot manifest totals

A dispatch planner polls a complete binary manifest to track how many
parcels are ready and the load they represent. Each four-byte record
contains two unsigned little-endian integers, first mass in grams and
then volume in decilitres. There is no header. All byte values are legal.
Only complete records contribute to the displayed totals.

The generator starts with 1,600 to 2,400 parcels. Eight incoming carts
add batches of 8 to 48 parcels. Several polls see the same contents
between updates. One poll catches a cart import partway through its last
record. After every fourth cart, a remeasurement replaces one earlier
record. Each poll supplies a fresh byte string without edit information.

## Summary and concatenation

The reply contains four elements in order.

1. The tuple of complete parcel count, total grams and total decilitres.
2. The full byte length.
3. Four byte sums grouped by position modulo four, including partial data.
4. The final three bytes, or the entire string if shorter.

To concatenate, rotate the right sums by the left byte length modulo four
and add corresponding columns. Keep the last three bytes of the joined
tails. This reconstructs the same length, sums and tail as a direct scan
for any split. It therefore works in either grouping of three pieces.
The low and high columns give each total after subtracting the unfinished
record. Keeping three bytes even for an aligned piece matters because
prepending another piece may shift the record boundaries.

For example, the seven bytes `e2 04 23 00 f4 01 0c` report one parcel,
1,250 grams and 35 decilitres. Appending `00` completes the second parcel
and changes the totals to 1,750 grams and 47 decilitres.

## Online control

Each call to `special()` creates an independent reader. Its `apply(data)`
method retains the latest contents and reply. Equal contents reuse the
reply. For an append or truncation the reader verifies the entire shared
prefix. For equal-length corrections it compares 1,024-byte blocks from
both ends. It subtracts the old column contributions and adds the new
ones in the remaining interval, rounding its start down to a record
boundary. Wide intervals and other length changes trigger a full scan.

A merge uses constant space and a fixed number of integer operations.
Scanning takes linear work and temporary space for strided byte slices.
Even a repeated poll can require comparing the whole manifest. The
reader keeps one snapshot between calls and cannot detect malformed
values or infer a missing byte inside the file.

Run `python3 -B check.py` with Python 3.10 or newer for independent record
decoding, split and associativity checks, interleaved readers and retained
answers.
