# Auditing edits inside cached interval scans

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with trusted local modules. The script reports counts per trace and exits with an error on disagreement. Each implementation is checked against a separate oracle.

## Display carousel

A cue turns a five-position carousel, holds it for a specified duration and carries a catalog number. Two positions face the viewer. A positive hold in either position contributes to the number of visible cues, total visible duration, first and last visible markers, and the number of switches between the two visible poses. Markers include the absolute offset, catalog number and a Boolean for the center position.

The scanner joins adjacent summaries in order. The oracle instead collects visible cues directly and counts changes between neighbors. For repetitions it enumerates five rotations and a remainder at the original offset. Every five steps restore the starting position. A nonzero step visits each position once per cycle, so successive visible poses alternate. This also handles counts up to 2⁶³ − 1 without materializing them.

The ordinary traces revise cues and read previews before and after edits. The adversarial trace grows a changed region to a quarter of a page, extends it beyond that boundary, and repeats the pattern on a clipped page. An earlier edit changes the state reaching the page. An unchanged suffix may then have a different effect. The trace also checks ranges abutting the changed region, deferred writes across empty reads, direct whole-range fallback, power reuse, and clearing after a write.

A second reduction returns the original cue with the longest hold, breaking ties toward the left. Changing a weaker cue can leave a parent's winning object unchanged. Removing that winner later must still expose the revised child. The test includes simultaneous changes under shared parents.

## Scope

Items and contributions are immutable and unhashable. Comparison, truth testing, iteration and representation on these objects raise errors. The audit compares full results recursively by type and value, checks mutator returns and revisits saved answers after dropping the engines.

The supplied traces exercise 1,176 operations per engine, including 712 queries, 288 repetitions, 168 replacements and eight clears. Coverage is limited to valid sequential calls and two reductions. A page storing one incoming state can require repeated scans when that state changes frequently. The audit checks correctness and does not measure that cost.
