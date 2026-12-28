# Book reprint shortlist

A publisher reviews a shortlist of titles for the next short print run.
The score is committed copies minus copies on hand. A positive score
indicates a shortage. A negative score indicates spare stock. The list
always contains k titles, even when fewer than k have shortages. It
supports planning and does not itself authorize printing.

A title's position in the initial score tuple is its permanent ID. Each
feed replaces the scores of distinct IDs. After applying the entire feed,
return the k IDs with the largest scores, breaking ties by smaller ID.
An empty feed still requests the current list.

## Synthetic demand

Each case has 3,072 titles and 12 shortlist positions. Four perennial
sellers receive recurring orders. A different group of 48 titles is
featured every eight feeds. Customers also order from the entire
catalogue. Orders range from one to three copies.

The shop schedules a 32-copy run when a shortage reaches 16 copies
and no run for that title is pending. Copies arrive three feeds later.
This rule depends only on each title's shortage. The generator combines
all receipts and orders per title into one replacement. There are 48
trading periods and one extra dashboard refresh between periods 24 and
25 with no new data.

## Manual implementation

`special(initial, k)` creates a sorted shortlist and a min-heap of waiting
titles keyed by negative score and ID. The last shortlist key separates
the two groups. Distinct IDs in a feed let each update use that previous
cutoff throughout the batch.

On `apply(batch)`, changed waiting titles get fresh heap entries. The
current key object for each ID identifies its live entry even if a score
later repeats. The implementation discards obsolete entries at the root
and rebuilds the heap when its size exceeds twice the waiting population.

After reranking any changed incumbents, exchange the best eligible
challenger for the worst remaining incumbent while the challenger ranks
higher. Each promotion is final for this feed because subsequent
challengers rank no higher and demoted titles rank below the surviving
incumbents. Merge the promotions into the shortlist and return an
immutable tuple of IDs.

Building the heap and extracting k titles costs O(n + k log n) for n
titles. Each replacement creates at most one stale entry. Heap operations
cost O(log n), with occasional linear compaction. Sorting the shortlist
costs at most O(k log k) per feed. Working storage is O(n). Dense updates
or a shortlist near the size of the catalogue can favor full sorting.

Run `python3 -B check.py` here with Python 3.10 or later. Checks use a
stable full sort on each feed, interleave independent shortlists and
recheck old replies. They cover both seeds, empty feeds, ties, repeated
scores, large score changes and full-catalogue replacements.
