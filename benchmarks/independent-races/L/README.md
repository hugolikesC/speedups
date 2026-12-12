# Overlap of two document masks

How many pixels contain both ink and an annotation? Each layer arrives as an immutable tuple of sorted start and exclusive stop positions in a row-major raster. Runs within a layer are disjoint. The answer is one exact integer.

All three synthetic inputs are 2,048 by 160 pixels, with 96 strokes per row per layer. For a given seed, the stroke widths, jitter and total foreground area of each layer stay fixed. Only the spatial grouping changes. `l-strokes` interleaves single strokes, `l-clusters` uses groups of eight and twelve, and `l-columns` places the layers in neighboring columns. Every method receives the same two endpoint sequences. No raster, additional index or saved result is supplied.

## Three implementations

**Direct** takes one native sort of the combined endpoints. Let `R(A)` be the sum of right endpoints of mask A, at odd indices starting from zero. Its foreground length is twice `R(A)` minus the sum of all its endpoints. Sorting the endpoints of A and B together gives the transitions of their symmetric difference. Tied transitions at the same position contribute zero intervening length. Substituting the three lengths into the intersection formula gives

```text
overlap = R(A) + R(B) - R(sorted(A + B))
```

**Merge** applies this identity in bounded portions. Each step takes up to 512 endpoints from each input. It uses the smaller first omitted endpoint as a cutoff and bisects the other input. Only equal values can straddle the cutoff out of order. The step sorts at most 1,024 endpoints and sums the odd positions according to each input's global index and the combined index. If one input ends, it contributed an even number of endpoints, so all remaining terms cancel. Every nonfinal step consumes at least 512 endpoints.

**Leap** compares runs directly. On overlap, it adds the shared length and advances the run that ends first. On a gap it advances a single run unless at least four can be skipped. It then searches at most 128 runs for the first endpoint strictly past the opposite start. Rounding that endpoint's index down to even preserves the first possible overlapping run. Each step processes up to 64 comparisons of run pairs, with a bounded bisection per comparison.

## Check and measure

Use Python 3.10+ and the standard library.

```sh
python3 -B check.py --quick
python3 -B check.py --bench
```

The quick check reconstructs pixel masks for an independent bitwise intersection and tests generator restart and closure. Full checks include three seeds, 4,096 exhaustive small pairs and 122 boundary cases. The optional benchmark runs each method separately. It also times an ordinary linear sweep using paired iterators.

One run gave the following median process CPU microseconds over seven shuffled rounds. All methods start fresh, including generator creation and consumption. Input generation and verification are outside the timer.

| Layout | Direct | Sweep | Merge | Leap |
|---|---:|---:|---:|---:|
| Interleaved strokes | 781 | 909 | 733 | 2,844 |
| Mixed clusters | 676 | 809 | 658 | 676 |
| Neighboring columns | 618 | 765 | 603 | 74 |

The crossover depends on spatial layout and runtime. These are isolated procedure times. Running both procedures can spend more time than a direct call. The endpoint representation is appropriate when existing software already supplies sorted runs. Converting dense images or building an index would add work. Python endpoint tuples can occupy more space than a packed bitmap.
