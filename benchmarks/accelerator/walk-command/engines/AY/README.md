# Sharing paths across workflow queries

Simple cases and a bounded trace of up to sixteen states can finish before graph allocation. Exact state comparisons resolve collisions in the trace mask. Remaining requests are grouped by start. A forward walk stops on reaching a marked state. Unwinding its temporary links separates any new cycle from the reverse trees feeding it.

One array holds a cycle in successor order and the current path through a reverse tree. A cycle entry stores the negative cost of the prefix preceding it. A tree entry adds its departure cost to its parent’s value. Subtracting the destination value from the start value pays for the walk, with one lap total added per wrap.

Prefix differences fit within 400 billion. Through nine trillion steps even the product including one extra lap plus this correction fits signed 64 bits. Longer products use big integers with independent result storage.

Time and space are linear in states plus requests. A probe miss can discover a longer path than the request needs.
