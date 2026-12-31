# Cable reel margins across tray layouts

A planner wants to estimate the average length left on a reel after cutting parallel cable runs. All lengths are integer millimetres. Each scenario picks one row from each of four independent tables for a single cable type.

- Reels give nominal length, leading trim, trailing trim and a test sample cut once per reel.
- Trays give the number of parallel runs, full section count, section length and partial section length.
- Detours give the number and height of vertical drops followed by the number and arc length of bends.
- Finishes give two end leads, service loop count and length per loop.

Every run follows the same route. The result sums signed margins across all combinations. Divide by the combination count for the mean. Surpluses can cancel shortages. The synthetic choices assume equal weight and ignore tray capacity and installation constraints.
