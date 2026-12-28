# Reuse equal values and skip rankings decided by ties

This implementation works on one complete job. It keeps no state between calls. A watched job starts with the first frame's replacements already applied. A scan of the later replacements identifies which fields can ever differ from that starting state. The scan costs one comparison per later edit and makes no callback calls.

## Fixed inputs

When the fields stay fixed, one ordered request repeated throughout the job needs one reply. If that request repeats a single item, all positions must tie. For a ranking the first k positions are then known without evaluating the item.

For a single order with fewer than 16 positions the general path maps directly. Larger orders group equal integers before scoring. Multiple orders share a single lookup over their union. For at least 16 score inputs a second grouping checks for equal raw scores so they can share the post calculation. Equal ordered vectors of final values can share a reply even when their input keys differ.

For example, if many distinct keys give the same best value, the first k occurrences win whenever there are at least k such positions. The code counts these ties on larger frames and searches forward from each match. The searches cover disjoint intervals. A single winner uses the first maximum. Other rankings use a stable descending sort of positions.

## Changing fields

A score call registers its key with every varying field it reads. An effective replacement expires all registered keys for that field. If no previous read changed, a deterministic callback takes the same branches and returns the same value. Obsolete registrations on other fields can cause extra evaluations. They cannot conceal a change. Every new evaluation records reads even when its final value is unchanged. The post lookup is independent of the fields.

On the same ordered request, a score change below the previous kth value cannot affect the winners if both values stay below it. For an edit touching the cutoff, a lazily built set identifies keys occurring at or before the last winning position. A key absent from that prefix loses a tie even if it appears repeatedly later. The code saves every new value, including those that leave the ranking unchanged.

## Costs and limits

With ordinary hash costs, grouping, mapping and tie searches take linear work in the positions visited. Ranking by sorting takes O(n log n) for n positions. Tuple equality and hashing can still inspect every position. Tracking adds work per read and per expired registration. Each removed registration was created by a previous read. The lookup tables can grow with the distinct keys, distinct raw scores, recorded field and key pairs, and different ordered requests in this job. Large integers add hashing and comparison costs.

The threshold of 16 is a heuristic. Short requests can repeat expensive calls. Mostly unique keys and scores, cheap callbacks, broad edits or few ties can make the tables and extra scans more expensive than direct calculation. This approach needs the complete batch to identify constant fields and group fixed requests.
