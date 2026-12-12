# Deliver the first useful record sooner

A live dashboard might need only the alarms in a stream of ordinary samples. On a synthetic feed of 4,096 Server-Sent Events (SSE), 41 were alarms. Reading all 105,345 bytes and returning those 41 records took **0.392 ms with the optional C extension**, 1.015 ms with the Python parser and 1.746 ms with the incremental reference. That is 4.45× and 1.72× the reference throughput. The native reader processed 256 MiB/s on this input.

All three readers filter before constructing output events. The reference uses an incremental UTF-8 codec and built-in text splitting. The Python parser recognizes runs of simple frames and uses them only if every newline is accounted for. Irregular blocks go through the full field parser. The C extension scans bytes directly, grows a buffer for unfinished lines and builds a list of data values only when a second data line arrives. Both candidates enforce line, block and data field limits. The reference has no such limits.

Skipped events still update the last ID and retry delay. Even an ignored comment is checked for malformed UTF-8. A blank line completes the event, so a partial record at EOF is discarded.

## Measured parsing cost

These are median wall times in milliseconds on CPython 3.15.3, macOS Arm, with Apple Clang 21.0.0. Each row has 4,096 input events except the eight 64 KiB payloads. The last column divides reference time by native time.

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

The Python path was slower for multiline events with IDs and for named LF events. JSON validation and aggregation reduced the native advantage to 1.16×. Compiling and loading the extension cost 446.66 ms separately. At the measured savings over Python, it would take about 718 alarm feeds of this size to recover that cost. A reusable local build avoids recompiling for each run.

## First output, memory and full scans

On 256 multilingual log lines in 4,096-byte chunks, the lazy reader yielded the first line in **1.208 µs**. The incremental codec took 17.708 µs to translate newlines and split the first chunk. Both had the same bytes in memory. Peak Python allocations fell from 61,388 to 14,028 bytes, measured separately with `tracemalloc` excluding inputs and retained output. The full scan was slightly slower at 49.166 versus 47.958 µs. Adding 8,192 bytes to the middle line changed that to 55.625 versus 65.167 µs.

A separate **simulation** released 128 measurements at one per millisecond in groups of four. The first eight were available at 7 ms. Processing on arrival gave their mean at 7.020 ms, close to the streaming reference at 7.016 ms. Waiting for the last group gave it at 127.031 ms. The 120 ms gain comes from the release schedule. Local processing actually rose from 0.455 to 0.618 ms. With all bytes available immediately, both Python strategies took about 0.033 ms to that first mean.

## Reproduce

```sh
python3 -B check.py --native
python3 -B bench.py --native --events 4096 --repeats 11 --json
python3 -B bench_lines.py --repeats 11 --extra-payload-bytes 0 --json
python3 -B bench_lines.py --repeats 11 --extra-payload-bytes 8192 --json
```

Input generation and chunking happen before timing. The SSE benchmark checks full outputs against an independent decoder, warms each method once and rotates execution order over eleven runs. Timing includes a fresh parser and finalization. All data stays local. Omit `--native` to run with the standard library alone.
