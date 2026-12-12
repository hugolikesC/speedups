# Why one extra byte slowed a line reader

One extra byte per chunk moved a wide log off the line reader’s fast path. At 65,537 bytes per chunk, a bounded search took **87.5 µs** for a full scan versus **1,192.5 µs** for `iter_lines`. The gain was 1.68× against a buffered incremental codec at 147 µs. For seven-byte fragments, joining the entire input and splitting it directly won.

```sh
python3 -B challenge.py
python3 -B challenge.py --sweep
python3 -B challenge.py --native --sweep
```

The first command uses the standard library. The last one reproduces the panels below on a system that can build the optional SSE extension. All inputs are generated locally.

## Full scans

Fresh scans include reader setup, byte slicing, decoding, summing line lengths and finalization. Times are median CPU microseconds on CPython 3.15.3, macOS Arm. After validation each method gets one warmup and five measured rounds in shuffled order, with two scans per round. Fixture creation is outside the timer.

| Records | Chunk bytes | Codec | iter_lines | windows | Direct |
| --- | ---: | ---: | ---: | ---: | ---: |
| 12 wide, LF | 65,536 | 146 | 196.5 | 90.5 | 162 |
| Same bytes | 65,537 | 147 | 1,192.5 | 87.5 | 162 |
| 30 varied, mixed endings | 32,768 | 319 | 664 | 104.5 | 197 |
| 1,024 short, CRLF | 4,096 | 144 | 202.5 | 155.5 | 140.5 |
| 256 short, CRLF | 7 | 733 | 586.5 | 540.5 | 191.5 |

On the second row, warm scans with prebuilt chunks took 1,180 µs for `iter_lines` and 82.5 µs for `windows`. Fresh scans including JSON decoding and summing sequence numbers took 1,486.5 and 390.5 µs. The 13.63× framing gain fell to 3.81×. The script also reports the cost of a single contiguous input.

Direct splitting waits for EOF. On seven-byte chunks it took 173.06 µs to return one row and close, versus 2.44 µs for `windows`. First-row timings include setup and close, repeated 16 times per round. The codec has no byte limit and may hold a trailing CR.

The sweep crosses five payload sizes before base64 encoding (0, 48, 384, 3,000 and 18,000 bytes), three line-ending patterns and six chunk sizes. Direct splitting led in 40 of 90 fresh scans, the codec in 19, `windows` in 22 and `iter_lines` in one. The two best medians were within 5% in eight more. All 22 wins for `windows` came from the two widest payload classes. These counts describe this grid only. Timing noise can change close results.

## Why this works

`iter_lines` checks for LF-only input up to 64 KiB. Larger chunks use a regular expression. `windows` searches disjoint spans starting at 4 KiB and quadrupling in size. Each span ends by the last legal delimiter position. Finding LF bounds the search for an earlier CR. A partial row carries across chunks. After a CR the reader skips exactly one following LF, even across empty chunks.

At a known boundary, dense records can use byte splitting through a real delimiter within 16 KiB and the line cap. The prototype handles bytes, strict UTF-8, empty lines and a final partial row. A bytewise oracle checks 270 traces for content, source pulls and error types. Eager splitting is checked only for content and errors. All timed rows must match their generated originals.

## Event streams

The SSE probe compares 512 named frames with 16 events interspersed among 496 keepalive comments. From 1,023 to 1,024 bytes per chunk the Python parser fell from 394 to 212 µs for named frames but rose from 107 to 444 µs with keepalives. The native parser took about 113 µs at both widths for named frames and 21 to 23 µs with keepalives. These are wall-time medians from five rotated rounds with fresh parsers and prebuilt chunks, excluding compilation. Both widths split frames and use the same call count per feed. The split positions still change.
