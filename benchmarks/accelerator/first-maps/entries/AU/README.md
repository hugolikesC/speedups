# Boarding bay letters for transit departure signs

A sign controller needs a narrow boarding bay column beside a list of departures. Each printable ASCII row contains the time, terminal code, route number and a single bay letter from A through H. For example, `05:00 S00001 1 A` contributes `A`. Every position matters, including repeated rows.

The synthetic schedule spans 16 terminals with eight services each. Every service has one departure per quarter hour from 05:00 through 20:59. Within an interval each terminal and bay pair occurs once. Different intervals have disjoint departure times, giving 8,192 distinct rows across 64 intervals. The seed sets the starting terminal, route numbering, departure offsets and bay rotation.

The feed ends at the bay letter, with no trailing spaces or line terminator. This lets `convert` take the final character regardless of the route number's width. Each call to `fast` constructs a single `itemgetter` for that position and maps it over the rows in order. The result is a tuple of letters. This needs no parsing of earlier fields or dictionary of repeated rows.

The batch operation still visits every row. Constructing the getter and map can outweigh the work for a very short list. A format with multi-character bays or trailing notes would require a different field extraction rule.
