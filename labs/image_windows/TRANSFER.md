# When does a native window filter pay for itself?

[transfer.py](transfer.py) starts with packed Python and defers a local C build until enough work has arrived. It reuses the library across different images and window sizes. It never caches image results.

```python
from transfer import automatic

with automatic() as session:
    planes, = session.apply([bytes(range(18))], 3, 6, 2, 3)
    assert planes.minimum == bytes([0, 1, 2, 3, 6, 7, 8, 9])
    assert planes.maximum == bytes([8, 9, 10, 11, 14, 15, 16, 17])
```

Arguments after the frames give image height, image width, window height and window width. Each frame contains row-major unsigned bytes. The session materializes one batch, copying mutable buffers, and returns one pair of valid-window planes per frame in input order. Allow room for the batch and its results. Without a compiler, `automatic` stays in Python. Build and load errors propagate.

Use `WindowSession(backend=loaded)` for an existing `NativeU8`. For a prebuilt library supply `WindowSession(lambda: NativeU8(path), setup_ns=estimated_load)`. Import `WindowSession` from `transfer` and `NativeU8` from `native`. Keep the same session open across calls. Set `setup_ns=0` to acquire on the first predicted saving when you already know a long stream is coming.

## Decision rule

Estimate the time saved by switching each batch to native code. Acquire once, before the first batch that brings cumulative savings to the estimated setup cost. The default is the 482.185 ms build plus load in [the earlier benchmark](timings.json). Override it with `automatic(setup_ns=...)` for a different environment.

The rounded estimates per frame in nanoseconds are

- Packed Python costs `5 × processed pixels × (4 + doubling passes)`. Processed pixels include repeated rows at tile boundaries.
- Native code costs `5000 + input pixels // 2`. Choose blocks if the output is at most one sixteenth as wide as the input. Otherwise use doubling. Widths up to three share a specialized loop.

Keep using Python for 1×1 and for nonpositive predicted savings. The rule sees the current batch size and shape, with no timing probes and no knowledge of later batches.

With exact costs, add up the cheaper per-batch costs as a common baseline. An offline choice with one reusable backend pays on top of that either setup or all forgone savings, whichever is smaller. If the rule never buys, it matches that choice. If it buys, the savings it missed before purchase are less than setup and it pays setup once. This gives a factor of two bound against that offline choice for the prescribed methods. Estimates and dispatch overhead remove this guarantee for observed times.

## How sensitive is the choice?

These are **projections** for separate fresh batches of 384×640 images with 63×63 windows. Times in ms use the [five-round warm medians](transfer.json) plus one of two measured setup costs.

| Frames | Default fresh choice | Python | Doubling + 845.41 ms | Doubling + 425.31 ms |
|---:|---|---:|---:|---:|
| 1 | Python | 34.96 | 845.52 | 425.41 |
| 13 | Python | 486.05 | 846.85 | 426.75 |
| 24 | Doubling | 911.92 | 848.22 | 428.11 |

A single frame and 24 frames give clear choices at both prices. The 13-frame decision reverses as setup gets cheaper. The warm savings per frame for the 24-frame batch cover the higher fee after 23 frames and the lower fee after 12. A load-only estimate using the first library's 351.73 ms load gives 10. A prebuilt file may load at a different speed.

As a second projection, start a separate session for each of the twelve batches. At the higher price the rule picks the cheaper of Python and the selected native method all twelve times. Summed warm medians plus setup give 2.392 s for the rule, 2.595 s for Python and 9.308 s for eager acquisition with the 1×1 shortcut. At the lower price the rule misses just the 13-frame batch, costing 59 ms extra. These projections exclude session overhead. A single long-lived session has different economics because it pays setup only once.

## Reproduce

```sh
python3 -B transfer.py --check
python3 -B transfer.py --rounds 5 --json > my-transfer.json
```

The Python 3.9+ check compares the histogram with direct enumeration on 588 small rectangles. It also exercises delayed acquisition, reuse, invalid input and a producer that recycles a single mutable buffer. The benchmark also requires a C99 compiler on macOS or Linux. Each live time sums one measured call per batch, including its session's own temporary build and load. The equal-fee estimate replaces both setup times with the eager fee. Fresh-batch estimates add that fee to the warm median when the rule would acquire immediately.

Each warm trial times complete batches after one calibration call. Very short batches run up to 32 times per sample. Method order is shuffled. The direct nested loop runs only for at most four million pixel visits per batch. Python startup, generating inputs and checking answers stay outside the timer. An independent sliding histogram stores a count for each intensity in a field wide enough to prevent carries. The lowest and highest occupied fields give the reference extrema. Valid windows in a crop are also valid in the source panorama. Nondecreasing exposure changes preserve both extrema, even with clipping.
