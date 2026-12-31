# Sliding carriage with a spring latch

A test rail has n marks one millimetre apart. A carriage starts, contacts an unloaded spring, releases it to a latch and finishes at four distinct marks in increasing order. Drag acts throughout. The latch retains the compressed spring, so the carriage recovers no energy. The report sums forward work over every possible placement of these events.

Drag is in millinewtons and stiffness in millinewtons per millimetre. Counting half-microjoules keeps both drag work and spring energy integral.

Fix any adjacent gap at d millimetres. Shifting the later marks back by d merges its endpoints, leaving three distinct marks among n minus d. Summing these placement counts weighted by d gives C(n+1,5). Weighting by d squared gives C(n+1,5) plus twice C(n+1,6). The specialist combines three linear gaps and one squared gap. Trillion-mark rails test integer arithmetic beyond practical fixture sizes.
