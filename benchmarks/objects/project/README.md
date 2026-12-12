# Export public benchmark records as ordinary JSON objects

`project.cases(seed)` reads four published reports at revision `8bb179f` and
returns three named lists of flat dictionaries. Each call starts from the
files and builds fresh records. The seed is ignored so that every sample
stays in recorded order. Treat each list as one stream even if a harness
supplies several seeds.

| Stream | Records | Fields | Compact UTF-8 bytes | Changes of ordered keys |
| --- | ---: | ---: | ---: | ---: |
| `project-request-rounds` | 240 | 3,000 | 68,085 | 239 |
| `project-pipeline-samples` | 1,584 | 10,098 | 157,078 | 784 |
| `project-startup-events` | 314 | 2,508 | 56,518 | 3 |

The last column counts adjacent records with different key tuples. Even
when the same names appear in a new order, the JSON output must follow the
new insertion order.

- **Round diagnostics.** Each case in [the request results](../../requests/test-313.json)
  opens with an information record. Its `calls.<method>` fields give case
  counts. Each recorded round then supplies one wide record with the
  checked digest and all `ns.<method>` columns in actual execution order.
  A diagnostics viewer can show whether an outlier ran early or late.
- **Chart samples.** The [pipeline results](../../pipeline/py313.json)
  become a long table with one record per method execution. The two
  original nanosecond components remain separate as `ns[0]` and `ns[1]`.
  `case_calls` is present only for methods with that case-level measurement.
  It should be counted once per case and method. Positions and round
  indices start at zero. Both exports retain all recorded rounds.
- **Startup events.** The [Python 3.13](../../pipeline/accelerated/startup/package-313.json)
  and [Python 3.15](../../pipeline/accelerated/startup/package-315.json)
  reports each contribute one extension record followed by every process
  sample. The `kind` field distinguishes binary size and digest from
  output size and digest. Each row identifies the Python version.

## Reproduce

Run `python3 -I -B -S -bb check.py` from this directory in a checkout with
the four reports. Python 3.10+ suffices. The loader resolves paths from
`project.py` and checks the file bytes against its `PINS` SHA-256 mapping.
No network, Git history, extension build or replay of the original programs
is needed.

The check validates the projections, counts and SHA-256 of the ordered
replies concatenated without separators. Each reply is produced by
`json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")`.
Input loading, checking and projection happen before any encoder receives
the records. These exports are dominated by short ASCII names, integer
measurements and hexadecimal digests. They provide limited coverage of
escaping and international text. No new timing was collected.
