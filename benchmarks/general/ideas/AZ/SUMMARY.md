# Sharing one byte buffer across overlapping range requests

Two dashboard panels show events 0 through 47 and 1 through 49. A cache keyed by endpoints treats them as separate requests. The renderer can expand the text for events 1 through 47 once and give each panel a read-only view of its range.

## When sharing is exact

The renderer in `experiment.py` receives an immutable byte sequence, a common table of 256 byte strings and a complete batch of ranges. Each input byte selects one table entry. Entries can have different lengths or be empty. Each reply concatenates the selected entries in source order. Ranges include their start and exclude their end. The caller receives every answer in request order, including duplicates.

Sharing requires each item to render identically in every range containing it. Compression with a fresh dictionary per request can violate this condition.

## Building the buffer

Group identical requests in a dictionary. Empty ranges return empty data. Single-byte requests reuse table entries. Sum the lengths of distinct longer ranges and find their span from the earliest start to the latest end. The default policy packs them if the sum reaches twice the span plus eight positions per key. Otherwise it caches exact repeats or renders each request directly if all ranges are distinct. The heuristic can miss reuse across distant groups.

Reserve one signed integer per boundary. Add one at each start and subtract one at each end. The running sum counts how many ranges cover each position. If the planner already knows coverage is continuous, it skips these marks.

Scan from left to right. After accounting for any change in coverage, replace the cell with the output length so far. For each covered position, append a reference to its fragment and add its length to the total. Save the final offset and join the fragments once.

The two offsets delimit exactly the requested text. The request covers every position between its endpoints. Empty fragments produce equal consecutive offsets.

## Costs and limits

For two or more requests, setup costs one dictionary insertion attempt per request and one planning visit per distinct range. The scan crosses gaps and temporarily holds a reference per covered position. Each longer view needs two offset reads. Counts and offsets must fit the signed cells. Each call rebuilds its index, so no invalidation is needed. Even a tiny view exposes the backing object and keeps it alive. All callers must be allowed to share it.

For longer ranges, every fragment in the buffer occurs in at least one distinct reply. Assembly therefore writes at most as many payload bytes as rendering each distinct range separately. This guarantee excludes index traffic, view creation and consumer reads. Requiring separate byte strings adds slices and can reverse the comparison.

## Observed work

In the event batch, 192 requests covered 48 distinct ranges and delivered 51,488 bytes. Exact range caching assembled 12,872 bytes. The shared buffer held 848 bytes. Expanding the full input required 263,008 bytes because the example deliberately placed 64 copies of a 4,096-byte message in an unrequested region.

For 192 palette crops covering 64 distinct ranges, exact caching assembled 24,480 bytes. The shared buffer held 666 bytes. Returning byte strings brought assembly and slicing to 25,146 bytes. These counts measure logical payload writes.

## Other applications

The programs in `trial.py` sort distinct ranges and process overlapping groups separately to avoid scanning distant gaps. Image crops use a fixed stride to locate RGB pixels. A sales exporter uses cumulative row lengths to slice CSV output after dropping void records. A signal viewer finds upward threshold crossings by checking the preceding sample in the original signal, then uses binary search to select each range of crossing positions. The adverse case uppercases short disjoint text fields. A search index requests these fields in shuffled order.
