# Advancing a delivery cart by complete circuits

One tick covers a leg and a crate exchange. The first three fields give successive route lengths in blocks. The next three give crate counts for the same stops. Both triples rotate left after the current leg contributes to the distance and elapsed time.

Three ticks restore both triples. Divide the requested tick count by three. Each complete circuit contributes the sum of each triple once. For one remaining tick add the first entry of each triple. For two add the first two entries. Rotate both triples by that remainder so the next leg appears first.

Each block adds 100 metres and 20 seconds. Each crate adds 15 seconds. Every tick adds another 45 seconds, even with no crates. These increments preserve any initial meter readings.

The calculation uses a fixed number of exact integer operations. Operand lengths grow logarithmically with the horizon. Signed inputs obey the same identities. Changes to the route order, exchange cost or travel speed would require a different formula.
