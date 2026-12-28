# Forecasting data recorder page writes

This application uses the `pack` operation from trial BF. A test stand
records status and channel readings in a buffer of 512 bytes. Records
cannot cross page boundaries. Before each new record, the recorder writes
the current page if the record would overflow it. A page that fills exactly
stays open until another record arrives. There is no final flush in this
forecast.

Each batch repeats an acquisition cycle. The output after every batch is
the number of bytes on the open page and the cumulative number of pages
written since the forecast began. The initial buffer can contain part of
an earlier run. Changes of recording mode preserve its contents.

## Two schedules

Each cycle starts with a status record of 8, 12, 16 or 20 bytes, then scans
one to three channel banks four times. A bank record has a four-byte
header and four to fourteen two-byte readings. The inputs contain only
record sizes. The carton examples use groups of four to seven small items.
The recorder produces five, nine or thirteen records per cycle, with the
same bank layout recurring four times between status records.

* Ordinary operation has six sustained runs of 30 to 60 cycles each.
* Calibration switches configurations every one to eight cycles and
  reports the buffer state at every switch. It starts with the same load
  and covers the same number of cycles as the ordinary schedule. The
  configuration changes can alter the total byte and record counts.

Short bursts leave less work over which to spread discovery of repeated
states. A change in record sizes can also change where a page ends.

## Specialist

`special(payload)` accepts the general packing format with positive
capacity, an initial load between zero and capacity, nonnegative repeat
counts and byte-sized positive records that fit an empty page. It consumes
batches in order. An empty batch preserves both output fields.

For a batch that fits in the remaining space, add its byte count directly.
Otherwise form the prefix sums of record sizes in one cycle. Start the
open page at the negative of its current load relative to the batch.
Divide the page end by the cycle length in bytes. The quotient counts
whole cycles and a binary search finds the last legal record boundary in
the remainder. The next record must open another page.

After a write, the page starts empty. If the same byte offset within a
cycle recurs, the intervening sequence of page boundaries repeats. The
specialist skips whole repetitions while leaving at least one byte for
the final open page. This preserves the exact-fill rule.

For a cycle of w records, building the offsets costs O(w) time and space.
There are at most w distinct starting offsets after writes. Each boundary
search costs O(log(w + 1)), and after a skip at most one repetition remains.
The method pays for all tables within the batch. A direct scan avoids that
setup and may suit small bursts better. The method requires fixed record
sizes and cannot report individual record placements.

Run `python3 -B check.py /path/to/trial.py` with the BF module. The check
compares the specialist and all three trial functions with an independent
record-by-record simulation, including exact fills, repeated boundaries,
zero copies and full initial pages.
