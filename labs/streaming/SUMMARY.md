# When does a streaming parser pay off?

A dashboard needs the alarms in a feed of ordinary samples. In a local test, just 41 of 4,096 Server-Sent Events (SSE) were alarms. Reading the full 105,345 bytes and returning those 41 took **0.392 ms with the optional C extension**, 1.015 ms with the Python parser and 1.746 ms with the incremental reference. That gives the extension 4.45× the reference throughput, or 256 MiB/s. Python reached 1.72×.

All three filter events before creating output records. The reference uses an incremental UTF-8 codec and built-in text splitting. Python batches simple frames only when it can account for every newline. Other blocks go through the full field parser. The extension scans bytes directly, buffers incomplete lines and allocates a list of data values only when a second data line arrives. Both candidates limit line bytes, block bytes and data field counts. The reference has no such limits.

Skipped events can change the last ID and retry delay. Even comments undergo UTF-8 checks. A blank line dispatches only blocks with a data field. The parser discards an unfinished event at the end of the stream.

## What the work costs

The table gives median wall times in milliseconds on CPython 3.15.3, macOS Arm, with Apple Clang 21.0.0. Each feed contains 4,096 events except the eight 64 KiB payloads. The ratio divides reference time by native time.

| Feed | Chunk bytes | Reference | Python | Native | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| Data only, LF | 4096 | 2.280 | 1.606 | 1.088 | 2.10× |
| Named, LF | 4096 | 3.061 | 3.194 | 1.346 | 2.27× |
| Named, CRLF | 4096 | 4.073 | 4.059 | 1.550 | 2.63× |
| Small chunks | 17 | 14.875 | 13.691 | 5.411 | 2.75× |
| Multiline with IDs | 512 | 5.717 | 7.917 | 1.940 | 2.95× |
| Select alarms | 4096 | 1.746 | 1.015 | 0.392 | 4.45× |
| 64 KiB payloads | 113 | 3.586 | 1.738 | 1.248 | 2.87× |
| Metrics with JSON | 4096 | 14.105 | 13.843 | 12.118 | 1.16× |

Python lost to the reference on multiline events with IDs and on named LF events in this run. Adding JSON validation and aggregation cut the native advantage to 1.16×. Building and loading the extension separately took 446.66 ms. Saving about 0.623 ms per alarm feed over Python would recover that cost after roughly 720 such feeds. Keep a local build to reuse it across runs.

## Earlier output and lower memory

On 256 multilingual log lines in 4,096-byte chunks, the lazy reader yielded the first line in **1.208 µs**. The incremental codec took 17.708 µs to translate newlines and split the first chunk. With the same bytes already in memory, the full scan took slightly longer at 49.166 versus 47.958 µs. Adding 8,192 bytes to the middle line reversed the order at 55.625 versus 65.167 µs. A separate `tracemalloc` run showed peak Python allocations falling from 61,388 to 14,028 bytes, excluding input and retained output.

A **simulation** released 128 measurements in groups of four at an average rate of one per millisecond. The first eight arrived by 7 ms. Their mean was available at 7.020 ms with the Python parser, 7.016 ms with the streaming reference and 127.031 ms when waiting for the last group. The release schedule explains the 120 ms difference. No network I/O was involved. Local processing rose from 0.455 to 0.618 ms. With all bytes available immediately, both Python strategies took about 0.033 ms to produce that first mean.

## Reproduce

```sh
python3 -B check.py --native
python3 -B bench.py --native --events 4096 --repeats 11 --json
python3 -B bench_lines.py --repeats 11 --extra-payload-bytes 0 --json
python3 -B bench_lines.py --repeats 11 --extra-payload-bytes 8192 --json
```

The SSE benchmark checks complete outputs against an independent decoder, warms each method once and rotates the order over eleven runs. Timing includes fresh parser setup and finalization. Input generation and chunking happen beforehand. All data is synthetic and stays local. Omit `--native` to use only the standard library.