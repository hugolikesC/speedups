# Photo library review by capture day

A photo editor shows filter counts next to a contact sheet. Each complete
snapshot lists photos in capture order. One photo occupies three bytes.

| Byte | Meaning of values 0 through 5 |
|---|---|
| Rating | Unrated, then one through five stars |
| Color label | None, red, yellow, green, blue, purple |
| Review stage | Unreviewed, rejected, on hold, selected, edited, exported |

Each field has a seventh bin for unknown codes from 6 through 255. The
summary contains the number of complete photos, the number of trailing
bytes, and a tuple of three histograms in field order. Each histogram is a
tuple of seven integer counts. A partial final record contributes every
field present. For example, bytes 5, 2, 3, 4 describe one complete selected
photo with five stars and a yellow label, plus a four-star rating for the
next photo.

## Snapshots

The catalog starts empty, then imports seven days of landscape photography
with 1,300 to 2,100 images per day. Some images already have camera ratings.
Each day contributes four more snapshots. The editor reviews 64 to 212
morning images, checks up to four scattered midday images, reviews 64 to
212 evening images, then marks the day's selections edited or exported.
This concentrates changes near the start and end of each day's sequence.
A check may leave the catalog unchanged. Only the full byte strings reach
the consumer.

## Counting and combining

`scan(data)` separates the columns with a stride of three. It counts codes
0 through 5 and puts the remaining bytes in the unknown bin. The empty
summary has zero counts throughout.

`merge(a, b)` shifts the right histograms by the left trailing byte count,
then adds corresponding bins. If the left part ends after a rating, the
first byte on the right belongs to the color column. The same shift applies
to every later byte. Adding the two trailing counts yields one more complete
photo whenever their sum reaches three. Since these shifts add modulo three,
any grouping of consecutive parts gives the same summary, including splits
inside records.

## Online implementation

`special()` creates an independent reader. Its `apply(data)` method stores
the current snapshot in blocks of 256 photos and compares each block with
the next snapshot at the same offset. It rebuilds on a length change.
With fewer than half the blocks changed, it joins the old and new changed
blocks separately, subtracts the old counts and adds the new counts. Every
block starts at a rating, and only the last can have a short tail. Unchanged
columns keep their previous histograms. For wider changes it recounts the
snapshot.

The reader retains one snapshot plus its summary. Even an unchanged snapshot
requires checking its bytes. Work and temporary storage are linear in the
snapshot size in the worst case. This format assumes a fixed field order
and reports counts without identifying which photos changed.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
complete answers with a byte-by-byte reference and exercise arbitrary
binary data, unaligned splits, both merge groupings and saved answers.
