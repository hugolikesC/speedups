# Counting conveyor laps and transfer costs

Each circuit occupies consecutive marker numbers. The loop comes first, followed by the common feeder and two launch arms. Small circuits can contain only a loop. Within a section each step increments the marker. Its final edge jumps backward.

The specialist shares one record per section. A prefix sum P counts signed milliseconds before each marker. Moving from s to t within a section costs P(t) minus P(s). Each jump from an exclusive section end e to marker b adds the correction P(e) minus P(b). These differences telescope across both transfers.

Adding the requested steps to the starting marker gives a position before correcting for jumps. Once the puck reaches the loop, a fixed shift gives its distance from the loop base. Integer division yields full laps and the final offset.

Indexing and answering take O(n + m) work. Sparse requests scan local sections instead. Each circuit has at most 135 markers, including a possible nine-marker remainder.
