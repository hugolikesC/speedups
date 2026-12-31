# Sizing workflow arrays before decoding

Read accepts one JSON array containing successors, signed costs and start and tick pairs. It scans the original bytes without copying tokens. The first closing bracket bounds a comma count that predicts the state count. This also gives the required cost count. The reader handles zero or one query directly. For larger batches it counts the remaining opening brackets before allocating the query slice.

Each output slice gets its exact length on valid input. Counts above 200,000 or inconsistent with the minimum encoded size fail before the corresponding allocation. Malformed input can still cause bounded allocations. Decoding verifies every separator and field range independently.

An integer consumes at most sixteen digits, safely within signed 64-bit arithmetic. A leading zero ends the number even after a minus. Extra digits fail the delimiter check. Only JSON whitespace may separate tokens.

The extra scans trade memory bandwidth for predictable storage. The format excludes fractional numbers and limits input to 16 MiB.
