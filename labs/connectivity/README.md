# Threshold connectivity on a fixed network

Answer `(u, v, limit)` by asking whether **some undirected path uses only edges with cost ≤ limit**. The bottleneck is the smallest sufficient limit. This is useful for flood depths, vehicle clearances and links admitted by a similarity threshold. For a minimum capacity or similarity requirement, negate both edge values and limits.

## Run locally

Python 3.9+ with the standard library is sufficient. From this folder run

```sh
python3 -B check.py
python3 -B bench.py --quick
python3 -B bench.py --rounds 5
python3 -B bench.py --case grid balanced --vertices 4096 --queries 8192 --batches 4 --skip-traversal --json
```

## Use

```python
from thresholds import Network, MergeHistory, ThresholdIndex

graph = Network(5, [(0, 1, 5), (1, 2, 2), (0, 2, 8), (2, 3, -3)])
queries = graph.queries([(0, 3, 5), (0, 3, 4), (0, 4, 100), (4, 4, -1)])
assert graph.sweep_once(queries) == [True, False, False, True]

history = MergeHistory(graph)
assert history.connected(2, 3, -3)
assert history.batch(queries) == [True, False, False, True]

index = ThresholdIndex(graph)
assert index.bottleneck(0, 3) == 5
assert index.batch([(3, 1, 2), (2, 0, 4)]) == [True, False]
labels = graph.partition(2)
assert labels[1] == labels[3] and labels[0] != labels[1]
```

From the parent folder, use `from connectivity import Network, MergeHistory, ThresholdIndex`. Edges and queries accept iterables of triples. Vertex IDs are Python integers in `range(n)`. Costs and limits accept finite Python integers and floats, excluding booleans. Integer values remain exact even beyond floating-point range. Each vertex can reach itself. For the bottleneck, equal endpoints return negative infinity and disconnected endpoints return positive infinity. Parallel edges are allowed, self-loops are ignored and ties are inclusive. Rebuild after network changes.

`batch` returns a fresh list of booleans in input order. Pass raw queries or reuse a validated `graph.queries(...)` packet with any network of the same vertex count. The graph and packets snapshot their inputs. Label IDs from `partition` are only meaningful for equality within that result.

## Which method to use

| Situation | Method | Work after building the network |
|---|---|---|
| One question | `graph.connected_once(u, v, limit)` | One unsorted scan, stopping as soon as the endpoints connect |
| One limit | `graph.partition(limit)` | Scan once, compare two labels per question |
| One packet | `graph.sweep_once(rows)` | Discard edges beyond the maximum limit, sort and sweep. Skip sorting at a single limit |
| Repeated offline packets | `UnionSweep(graph)` | Sort edges once, then process each packet in order of increasing limit |
| Arbitrary online questions | `MergeHistory(graph)` | Retain O(n) entries, follow at most ⌊log₂ n⌋ links per endpoint |
| Many online questions or exact bottlenecks | `ThresholdIndex(graph)` | Retain O(n log n) entries, answer each in O(1) |
| Small local searches | `Traversal(graph)` | Repeated bidirectional searches, expanding the smaller frontier |

For n vertices and m edges both online methods sort edges in O(m log m) and process them using union by size with path halving. History adds O(n) setup. The table adds O(n log n). The space figures above cover retained indexes after construction. Inputs, temporary sorting space, output and packet storage are separate. Bounds assume constant-time weight comparisons.

Both indexes record only successful joins. History keeps an uncompressed link when a smaller root is absorbed. The component at least doubles at every such link. Following all links at or below a cut reproduces the roots at that cut.

The table splices each pair of component lists in constant time, recording the joining cost on their boundary. Internal boundaries already cost at most that much. Any pair straddling that boundary first becomes connected at exactly the joining cost. Separate final components get infinite boundaries. Thus the maximum between two positions is the exact bottleneck. Two overlapping blocks of the largest power-of-two length fitting the interval cover it. A sparse table of maxima answers the query with two reads. Neither construction needs a recursive tree walk.

## Read the measurements

The benchmark generates fresh packets with a fixed seed and shuffles method order each round. All methods receive the same triples. It compares every ordered result with the offline sweep outside the timed region. Input generation and interpreter startup are excluded.

* **Build** includes snapshot validation, edge sorting where needed and index creation.
* **One** measures an independent build and one scalar query from raw inputs.
* **First** includes build, validation and the first complete packet.
* **Stream** includes that first packet plus the remaining packets. Each method builds once per stream.
* **Checked ns/q** times calls with validated packets and an existing engine. Each call includes any per-packet sorting, union work and output creation.
* **All known in advance** measures one filtered offline sweep of every packet combined, starting from raw data. It requires waiting for future queries. The **fixed_cut** comparison uses the known limit 7 on the ties case only.

The six synthetic cases cover a street grid, clustered links with bridges, an ascending chain, equal weights with parallel edges, balanced merges and small disconnected fragments. No real network data is required. JSON includes each round in nanoseconds, runtime metadata, counts and answer digests. Run [the summary](SUMMARY.md) commands to compare local results, including cases where setup costs dominate.
