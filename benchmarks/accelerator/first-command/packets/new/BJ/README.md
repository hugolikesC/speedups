# Moving orchestral instruments from truck to stage

Each venue has a triangular staging area with one instrument case per bay. Four requests share the same shipment and layout. Their order varies within each venue. Any eight consecutive requests contain a complete group, even when the batch ends partway through another venue.

The packing calculation matches case lots to padding plans by family. It totals the centimetres needed for long strips, short strips and cutting allowances. The travel calculation adds a separate round trip from the dock to each bay, also in centimetres.

The transfer schedule tracks case counts from truck to stage. At each interval, checkpoints hold or forward their existing cases simultaneously. A separate cart follows a fixed circuit past each row. Side rooms feed into the circuit. Each query returns the next stop and elapsed seconds.

The model assumes fixed travel times and ignores congestion and case weight.
