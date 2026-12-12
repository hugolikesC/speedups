# Exact minimum and maximum filters for image windows

A 63×63 window covers 3,969 pixels. Moving it one column changes just two strips of 63 pixels each. Reusing work across windows makes it practical to compute both the darkest and brightest samples at every position. Subtract the two planes for a local contrast map.

## What the speedup measures

On a 384×640 byte image, a direct C loop took 180.707 ms. A stronger C loop reduced rows and columns separately in 1.245 ms. Horizontal doubling followed by a vertical block scan took 0.109 ms, **11.44× faster than the separable method**. The [original run](timings.json) used three warm rounds on arm64 with CPython 3.15.3. Building the library took 258.9 ms and loading it took another 223.3 ms. At the measured warm rates, a fresh build would pay for itself against packed Python after about 13 frames.

Each horizontal pass merges adjacent or overlapping intervals. Their union doubles in length until the last pass reaches the requested width. Overlap preserves both extrema. The comparisons within a pass are independent, so a compiler can vectorize them. A vertical window uses a suffix of one block and, if needed, a prefix of the next.

## Does the result carry over?

The initial random image gave a minimum of zero and a maximum of 255 under every 63×63 window. The [new experiment](transfer.py) uses gradients, texture, shifted crops and changes of exposure. Across 12 batches it processes 142 distinct frames from 40×40 icons to 448×704 images. An independent sliding histogram supplies expected answers for both planes. Each policy covers 15,342,583 windows. Checks compare every output after the clock stops.

For 24 new frames at the original size and window, the first frame alone gave 142 distinct minima and 157 distinct maxima. Five shuffled warm rounds gave these median batch times divided by 24.

| Method | ms per frame |
|---|---:|
| Packed Python | 37.997 |
| Separable C | 1.231 |
| C blocks | 0.514 |
| C doubling | 0.117 |

Doubling still won by **10.55× over separable C** and **4.40× over blocks**. The choice reversed for 9×497 windows on 128×512 images. With just 16 output columns, blocks beat doubling by 2.33×. For 1×1 windows, Python can reuse the input bytes directly.

## When to build

The [session](TRANSFER.md) estimates the saving for each incoming batch from its size, tile overlap and number of doubling passes. It starts in Python and builds once when accumulated savings including the next batch reach the earlier 482.2 ms estimate. It reuses the library across different frames and shapes.

The first seven batches totaled 70 frames. Deferring took 181 ms, the eager session took 847 ms and Python alone took 167 ms. The next 13 frames triggered the build. That batch alone would stay in Python, since its forecast saving was just 460 ms. Across all 142 frames, the [measured totals](transfer.json) were 619 ms deferred, 857 ms eager and 2,669 ms in Python.

The two builds explain the apparent win over eager loading. Eager compilation and loading took 493.7 and 351.7 ms. The deferred build and load took 182.6 and 242.7 ms. Charging both the eager setup cost projects 1,039 ms deferred versus 857 ms eager. Waiting helps a short session but costs time if you know a long stream is coming. At the 24-frame batch rates, the eager setup would take 23 frames to recover. Loading alone would take 10. If you already have a loaded library, pass it to `WindowSession(backend=loaded)` to skip both costs. Setup and payback can vary on the same machine.

## Try it

For numeric row streams use `iter_extrema` in [windows.py](windows.py). For complete windows over row-major unsigned bytes use `packed_u8` or a session. Specify height before width. These commands use Python 3.9+ and a C99 compiler on macOS or Linux.

```sh
python3 -B check.py --native required
python3 -B bench.py --native required --repeats 3
python3 -B transfer.py --check
python3 -B transfer.py --rounds 5 --json > my-transfer.json
```