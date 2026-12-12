# Streaming events and logs

Read Server-Sent Events (SSE), plain logs or newline-delimited JSON from arbitrary byte chunks. Start consuming complete records while the source is still producing data. The readers are synchronous or asynchronous, keep state between calls and leave transport, decompression, retries and storage to the caller.

Python 3.10+ and the standard library are sufficient. An optional CPython extension accelerates SSE. The examples and measurements use only local, synthetic data.

[Measured results and limitations](SUMMARY.md) · [SSE decoder](sse.py) · [Line reader](lines.py) · [Incremental aggregates](consumer.py)

## Check and benchmark

Run these from this directory.

```sh
python3 -B check.py
python3 -B bench.py
python3 -B bench_lines.py
python3 -B latency.py
```

The check runs the test modules, compares all available SSE implementations to an independent reference and replays complete feeds through the JSON consumer. Use `--json` for machine-readable results. The benchmark includes setup of a fresh parser for every stream. Fixture construction, compilation and input chunking are outside the timed loop. Timing ratios use the median reference time divided by the median candidate time. A ratio above one means the candidate completed sooner.

## Read an event as soon as it is complete

```python
from sse import iter_events
from consumer import FeedConsumer

parts = [
    b'id: 42\r\nevent: metric\r\ndata: {"sensor":"caf\xc3',
    b'\xa9","value":7,"unit":"ms"}\r\n\r',
    b'\n',
]
feed = FeedConsumer()
for event in iter_events(parts, events={"metric", "log"}):
    update = feed.accept(event)
    print(event.id, update.channel, update.data)

assert feed.finish().metrics["café", "ms"].mean == 7
```

For a package import from the parent directory, use `from streaming import iter_events, FeedConsumer`. Both interfaces accept a source that yields one byte at a time. Pass HTTP body bytes after all transport framing and decompression. The decoder expects UTF-8.

- `iter_events(chunks)` and `aiter_events(async_chunks)` yield `SSEEvent(event, data, id, retry)`. The retry field is an integer in milliseconds or `None`.
- For manual control, create one `SSEParser()` per stream. Call `feed(chunk)` for a list or exhaust `iter_feed(chunk)` to consume lazily within a chunk. Finish with `finish()` to validate any partial UTF-8. Closing an active iterator before exhausting it invalidates the parser.
- A blank line dispatches an event if at least one data field occurred. A final unterminated event is discarded. The decoder accepts LF, CRLF or CR, strips one leading UTF-8 BOM and joins multiple data values with LF. A trailing CR takes effect immediately. A following LF is swallowed even in another chunk.
- `events="alarm"` selects one name. A collection selects several. Unnamed events use `"message"`. Skipped records still undergo field, byte-limit and UTF-8 checks. IDs and retry values persist. The `last_event_id` and `retry` properties expose the most recently accepted fields.
- By default, `UnicodeDecodeError` signals malformed input when the line is decoded or the stream ends. `errors="replace"` substitutes U+FFFD. `iter_feed` can deliver good events before a later error in the same chunk. A failing `feed` call raises without returning a list. Start a new parser after a stream error.

The field rules follow [Parsing an event stream](https://html.spec.whatwg.org/multipage/server-sent-events.html#parsing-an-event-stream). The decoder is a framing component. Reconnection and replay policy belong to the application.

### Resource limits

| SSE setting | Default | Measured quantity |
| --- | ---: | --- |
| `max_line_bytes` | 1,048,576 | Bytes of one line |
| `max_event_bytes` | 8,388,608 | Sum of line bytes in one block, including ignored fields and comments |
| `max_data_lines` | 65,536 | Data fields, including empty values |

The counts exclude line terminators and the initial BOM. Use positive integers. Retry fields accept up to 18 significant ASCII decimal digits. Violations raise `SSELimitError`. These limits bound wire content. Python objects, caller-owned chunks and returned lists require additional space. Use the lazy API for large input chunks.

## Read logs and NDJSON

```python
from lines import iter_lines, iter_ndjson

assert list(iter_lines([b"one\rtw", b"o\nthree"])) == ["one", "two", "three"]
assert list(iter_ndjson([b'{"ok":', b'true}\n42\n'])) == [{"ok": True}, 42]
```

`LineReader`, `iter_lines` and `aiter_lines` accept bytes, bytearrays or memory views. The line limit defaults to 1 MiB. LF, CRLF and CR delimit lines. All other characters, including an initial BOM, remain data. Use `eof="emit"` for an unterminated last record, `"drop"` to discard it without decoding, or `"error"` to raise `UnterminatedLineError`.

`iter_ndjson` skips blank lines by default, accepts any standard JSON value, rejects nonfinite numbers and reports malformed JSON with its physical line number. Duplicate names use the final value. For stricter object feeds, send each string from `iter_lines(chunks, keep_empty=False)` directly to `FeedConsumer.accept_json` so each object is decoded once.

## Optional JSON consumer

`FeedConsumer.accept(event)` returns a decoded update immediately. Use `finish()` for a detached snapshot at any time. A named event supplies a missing JSON `kind`. A conflicting kind, duplicate key, invalid numeric value or exceeded cardinality limit raises `FeedError` without changing the aggregate.

- A `metric` record needs a string `sensor` and a numeric `value`. The `unit` is optional. Accumulators are keyed by sensor and unit. Integer-only sums stay integral. Mixed sums track the exact binary values of the parsed numbers and round the total on output. The running total must stay in finite floating-point range.
- A `log` record needs string `text`. Only the newest suffix within both retention limits is kept. Other event kinds pass through and contribute to channel counts. An optional nonnegative `seq` is exposed without reordering.
- Defaults are 128 retained logs, 65,536 original JSON characters across retained records, 1,024 channels, 1,024 metric series and 1,048,576 Unicode characters per record. Use `max_logs=0` to disable history. Labels have a 256-character limit.

The consumer decodes each record once. Retained logs and returned snapshots get separate copies of every JSON object and array. Mutating one leaves the others unchanged. This adds work when accepting a log and can use more memory than storing the input text. The character limit counts the original string, including escapes and surrounding whitespace. It does not cap heap bytes.

## Optional native SSE parser

The local builder needs ordinary GIL-enabled CPython, Python development headers and a C11 compiler on a Unix-like platform. The macOS build also uses the command-line SDK. Each of these commands builds in a temporary directory, then tests or benchmarks both backends.

```sh
python3 -B check.py --native
python3 -B bench.py --native --events 4096 --repeats 11
```

For repeated use, compile once and reuse the returned module path with the same interpreter. Only load a trusted local build.

```python
from native import build, load
from sse import iter_events

NativeParser = load(build(".native-build"))
events = iter_events([b"data: ready\n\n"], parser_type=NativeParser)
assert next(events).data == "ready"
```

`python3 -B native.py .native-build` also prints the compiled module path. Pass it to `check.py --extension` or `bench.py --extension` to skip compilation. Importing the package never triggers a build. The extension accepts the same parser options and returns the same event type. The native measurements cover macOS on Arm. Other platforms and compiler configurations require local verification.
