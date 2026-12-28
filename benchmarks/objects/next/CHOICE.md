# Joint is the fixed UTF-8 candidate

The [published decision rule](PLAN.md) chooses the lowest sum of complete stream medians on 37 known streams. All five methods passed the independent contract checks on CPython 3.10, 3.13 and 3.15. All libraries matched every byte in the development group.

| Method | Sum on CPython 3.13 in ms | Streams faster than Joint |
|---|---:|---:|
| A, released | 6.2292 | 15 |
| B | 8.0837 | 8 |
| Reuse | 5.8348 | 5 |
| Strings | 5.4457 | 27 |
| Joint | 5.4341 | 0 |
| Configured standard JSON | 60.2538 | 0 |
| orjson | 6.7555 | 7 |
| UltraJSON | 36.8747 | 0 |

The development stream totals cover 7,426 objects and 11,411,730 bytes. The gap between the two fastest totals was about 12 microseconds. Strings won more individual streams. This ranking chooses the method to evaluate and is weak evidence about the best default. Joint can keep up to 64 KiB of scratch after a call. The [released writer](../../../docs/fastobjects.md) frees its temporary buffers.

See the [raw rounds](development.json), [selected source hash](choice.json), [all sources](sources.json), [implementation](../joint/README.md) and [resumption protocol](RESUMPTION.md). The selected method stays fixed for the documents, length diagnostics and ten new application streams.
