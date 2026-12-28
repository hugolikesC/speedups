# Elevation charts for a road atlas

These workloads use target B's `pressure` operation on a different signal. The atlas stores elevations in integer decimetres every 25 metres along a scenic road. Each chart needs its lowest and highest elevations and the largest net descent from an earlier point to a later one. A chart with no descent reports zero for that field.

For example, the profile 6, 1, 9, 7, 4 has a low of 1 and a high of 9. Its largest descent is 5. The low comes before the summit, so subtracting the low from the high overstates the descent.

## Workloads

`cases(seed)` creates one synthetic road of 24 to 30 kilometres. The grade changes gradually between locally generated targets, with small variations in each step. Both jobs use that same immutable profile. Windows include their starting sample and exclude the ending index. Results follow request order, including repeats. An empty window returns `None`.

* **Ordinary.** Export an overview and a detail chart at each kilometre mark. Each chart extends three kilometres or one kilometre on each side, clipped at the route ends. As the centre moves, neighbouring charts overlap without sharing a single event across the batch.
* **Adverse.** Refresh only the approach and exit insets at scattered junctions. The pair at each junction shares three samples. There is little repeated material to offset sorting, grouping or index construction.

## Specialist

`special(payload)` supports the integer profile operation. It first sums the requested lengths. If that total is at most the profile length, it scans the requested slices directly. Otherwise it records the position and height of each slope reversal, using the last sample of a plateau at a change of direction.

Two binary searches locate the turns strictly inside each window. The chart uses those turns and the original window endpoints. The endpoints of a monotone stretch include both extremes. A descent within one falling stretch is largest from end to end. A descent across several stretches can use the highest endpoint of its first stretch and the lowest endpoint of its last while preserving order. Keeping the window endpoints handles cuts through a slope or a plateau.

For N samples and R turns, indexing takes O(N) work and O(R) storage. Each indexed query takes O(log(R + 2)) work to locate the boundaries, then scans the interior turns and the endpoints. The call includes index construction, temporary slices and answer packing. No state survives the call. A jagged profile may have nearly as many turns as samples, making the extra work unhelpful.

Run `python3 -B check.py PATH_TO_TRIAL` with target B's Python file as the argument. The checks compare the three supplied methods and the specialist against a reverse scan, including short exhaustive profiles, plateaus, irregular windows and saved replies.
