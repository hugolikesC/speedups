# Travel along repeated stencil programs

The carriage follows consecutive stop numbers until a return edge. Within each program, the first return to the datum closes the production sheet. The next closes registration. The restart path ends at the last registration mark. Only the final program can omit either approach.

For sparse requests, a forward scan finds the first return. Following one more edge from the last mark identifies the datum after a restart. A sheet contains at most 649 states. Larger batches share a directory built by searching the successor tuple for the three return destinations.

Short walks run directly. Longer walks spend at most four moves reaching the sheet. The solver builds a travel prefix sum for each requested sheet. Dividing the starting offset plus remaining moves by the sheet length gives the lap count and final offset. Whole laps plus the difference of two prefixes give the exact distance.

Time and storage are linear in states plus requests.
