# A faster way to answer route questions

Imagine a road map where each road has a flood depth. For each vehicle, can it reach its destination without crossing water deeper than its limit? Each route may use any number of roads. A trip fails if even its shallowest available route has a crossing too deep for the vehicle.

This lab answers thousands of such questions on one undirected network. The limits can come in any order. It can also report the smallest limit that would let a chosen pair connect. The result concerns the worst crossing on the best route. Finding the shortest route or returning directions is a separate problem.

## Build the answer once

Start with every vertex isolated. Process edges from lowest to highest cost. Whenever an edge joins two groups, both groups can now reach one another. A common offline algorithm sorts the questions too. It answers each just after the last edge allowed by its limit. That approach is efficient if all the questions are available together. Incoming packets require either another sweep or a way to remember earlier groups.

The first index remembers which group absorbed each smaller group and the cost at that moment. To answer a question, follow the two histories only as far as the limit allows. If they end at the same group, the answer is yes. Each link at least doubles the group size, so a million vertices require at most 19 links per endpoint. Retained space grows linearly with the vertex count.

The second index lines up the vertices of each group. When groups join, it splices their lists together and records the joining cost between them. The largest cost between two positions now tells us exactly when the vertices could first reach each other. A table stores maxima for spans of length 1, 2, 4 and so on. Two overlapping spans cover any interval, so each lookup takes constant time. The extra table takes more memory and longer to build.

## What was faster

A local five-round run on arm64 macOS used CPython, a 576-vertex synthetic street grid with 1,196 edges and three packets of 1,024 questions. All stream times include input validation and building the data structure. Median times were 72.360 ms for repeated bidirectional searches, 2.660 ms for a union-find sweep reusing sorted edges, 1.875 ms for the group history and 2.210 ms for the table. Combining all future questions into one offline sweep took 2.502 ms. History was about 1.33 times faster than that stronger baseline.

The answer changes with reuse. For a single grid question an unsorted scan took 0.369 ms against 0.619 ms to build and use the history. If every question has the same known limit, build one set of group labels and compare them directly. On the equal-cost workload that took 1.747 ms for the full stream, ahead of history at 2.185 ms. These are local examples. Machine load, graph shape, question order and packet size all influence the outcome.

## Reproduce the comparison

Run from this folder with Python 3.9 or newer. Only the standard library is needed.

```sh
python3 -B check.py
python3 -B bench.py --quick
python3 -B bench.py --rounds 5
python3 -B bench.py --rounds 5 --json
```

The tests cover every simple graph through four vertices whose edges are absent or have one of two costs. An independent all-pairs calculation checks small networks, including parallel links, disconnected vertices, negative costs and exact ties. The longer tests use 8,192-vertex chains and balanced merges. Across 942 networks the checks covered 182,388 threshold questions, 32,401 bottlenecks and 222,366 pairwise label comparisons. The benchmark checks every returned answer and includes six synthetic workloads. The JSON output records each timing and a digest of the ordered answers.

Use an index when the network stays fixed across many requests. Rebuild it when roads or costs change. Costs and limits must be finite. A vehicle can always stay at its starting point, and disconnected endpoints remain unreachable at every finite limit.
