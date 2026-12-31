# Ribbon use and wear counters for a batch label printer

One tick prints a queued batch while a scanner registers the next batch.
The first four counters record registered items, registered cartons,
printed items and printed cartons. Subtracting printed from registered
gives the quantities waiting at the start of the tick.

The last three counters track ribbon consumed and roller travel in
millimetres, then printhead dot firings. Each item, carton and proof label
uses one pitch of ribbon. Every batch includes one proof. The roller also
reverses after cutting and advances again with the ribbon disengaged.
Item and carton designs require different numbers of heated dots.

The schedule repeats three to eight batches. Each tick clears the previous
queue and leaves a bounded new one, so cumulative meters grow at most
linearly. Travel and firings measure use. Predicting component failure
would require additional data. The model assumes uninterrupted supplies
and successful printing.
