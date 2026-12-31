# Total walking distance for a hiking club

A club organises progressively longer training walks on one marked trail. The first walk reaches the first marker and returns to the trailhead. Each subsequent outing adds one segment in each direction. Segment lengths increase by a fixed number of metres. A fixed number of new walkers join before each later outing.

The result is scheduled person-metres. Eight walkers covering a 500-metre segment in both directions contribute 8,000 person-metres. The literal calculation counts each segment for the party on that outing.

On outing w, counting from zero, the round trip covers w + 1 segments each way. Multiply that count by the sum of the first and last segment lengths to get the round-trip distance. Multiplying by attendance gives a cubic in w. The specialist sums its terms with one exact division.

The model assumes full attendance and completion. Very large schedules exercise integer arithmetic beyond realistic club sizes.
