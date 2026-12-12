# Live regression reports

`records.cases(seed)["suite-progress"]` returns one list of flat dictionaries.
Each entry is a complete report from a synthetic document exporter suite.
A private `Random(seed)` drives the simulated durations, skips and mismatches.
The generator draws only from `random()` and uses explicit ordering throughout.

Six builds pass through queue, compile, test and archive. Each build selects
six documents and three of four exporters. The omitted exporter rotates
between builds. Three workers take checks in manifest order. Each completion
triggers a new report after the worker picks up its next check, if any.
The lower worker number resolves a tie. Even builds skip one check.
Builds 2, 3 and 5 each produce one to three mismatches.

The header includes progress counts, a message and a final `ok` flag that
stays null until archive. A running check pairs a null `result/<path>` with a
worker number. A skipped check pairs it with a reason. Finished checks report
a boolean and a duration. Mismatches add a signed line difference and a
multiline diagnostic with quotes, tabs and a backslash. Filenames include
Japanese, an emoji and accented text in composed and decomposed forms.

Live reports list running checks by worker and then settled checks in event
order. The archive restores manifest order. This can change insertion order
while retaining the final test report's keys. The next build drops all
per-check fields.

Run `python3 -B check.py` with Python 3.10 or later. It reconstructs the
worker schedule from the archived durations, checks typed fields in order
and compares repeated compact UTF-8 JSON output. Byte totals exclude separators
between reports.

| Seed | Reports | Fields | Bytes | Key set changes | Same-set reorders |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 129 | 4,397 | 130,600 | 116 | 6 |
| 2 | 129 | 4,387 | 129,926 | 116 | 6 |

These small reports range from 11 to 53 fields and share a stable header.
All times, messages and paths are synthetic. The figures describe input
coverage only.
