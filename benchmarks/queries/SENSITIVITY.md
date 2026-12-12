# When should a parcel dashboard index a delivery log?

A dashboard counts occurrences of a status in a requested window of an immutable log. The log here consists of 65,536 synthetic events with ten status codes, one byte per event. The direct method uses `bytes.count(code, start, stop)` without copying the window. The index records each position in a sorted list for its status. Two binary searches count positions in the same half-open window.

**On the mixed stream, immediate indexing first stayed ahead of direct counting at 128 requests. The online rule built on request 150 and first stayed ahead at 384.** These are sampled break-even points for this run. A win means lower median elapsed time than direct at that demand and every larger demand tested. The first winning sample for immediate indexing was close. Relative performance can change with Python version, load and request mix.

## Measurements

Each row starts from the raw log. Eager builds immediately and always searches the index. Hybrid also builds immediately but uses the cheaper quoted route per request. Online uses [AdaptiveQuery](../../speedups/queries.py), with no advance knowledge of the stream length.

| Mixed requests | Direct ms | Eager ms | Hybrid ms | Online ms |
|---:|---:|---:|---:|---:|
| 1 | 0.050 | 1.692 | 1.693 | 0.050 |
| 96 | 1.237 | 1.661 | 1.639 | 1.242 |
| 128 | 1.710 | 1.660 | 1.661 | 1.752 |
| 160 | 2.110 | 1.711 | 1.689 | 3.706 |
| 256 | 3.393 | 1.749 | 1.798 | 3.790 |
| 384 | 5.181 | 1.854 | 1.885 | 3.930 |
| 2,048 | 31.518 | 3.123 | 3.617 | 5.911 |

The online rule paid both for early scans and for construction. Stopping at 160 made it slower than every alternative in the table. At 2,048 it was 5.33 times as fast as direct and took 1.89 times as long as eager. If the stream is known to be long and queries are broad, early construction makes sense.

With only 64-event windows, online never built. Dispatch still cost enough to take 0.975 ms versus 0.400 ms direct for 2,048 requests. With only 32,768-event windows, eager first stayed ahead at 64 requests. Online built on request 49 and first stayed ahead at 128. The [cost bound](README.md) covers quoted work. It places no unconditional limit on elapsed time.

## Calibration matters

A separate synthetic log and independent requests yielded these median estimates in nanoseconds per request. Each quote comes from a batch of 32. The setup estimate was 1.903 ms, including disposal. Calibration itself took 38.43 ms excluding input generation. The table above assumes those quotes can be reused. Paying for calibration on just one mixed stream would erase the online gain even at 2,048 requests.

| Window length | Direct ns | Indexed ns |
|---:|---:|---:|
| 64 | 92 | 283 |
| 512 | 602 | 336 |
| 4,096 | 5,271 | 413 |
| 16,384 | 20,280 | 421 |
| 32,768 | 39,827 | 439 |

Changing only the setup quote to half or double its measured value moved construction on the mixed stream to requests 82 and 289. The first sustained wins moved to 256 and 512. The actual table and construction work stayed the same. A low estimate can cost more on streams that stop early.

## Reproduce

Run from this directory with Python 3.10 or newer.

```sh
python3 -B sensitivity.py --quick --rounds 3
python3 -B sensitivity.py --report results.json
python3 -B sensitivity.py --json > local.json
```

The [saved run](results.json) used CPython 3.13.18 on a shared arm64 Mac, seed 42719. The [script](sensitivity.py) samples window lengths uniformly from the five listed widths for the mixed stream. Start positions and requested codes are uniform among valid choices. Demand levels use nested prefixes. For each level, one warmup precedes seven rounds in shuffled method order. Timings include ordered result creation, dispatch, any index construction and release of temporary index state. Input generation and result checks occur outside timing. Every answer is checked against direct counting. Small edge cases also use an independent scan.

The index adds one Python integer position per event plus list storage. These timings assume an in-memory snapshot, reusable per-width estimates and no concurrent writes. The input distribution is synthetic and the results describe one machine.
