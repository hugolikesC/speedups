# Try a two-stage map in a fresh process

Run `try_stages.py` with the Python 3.10+ interpreter that has the `speedups-lab` 0.21.0 wheel installed. The script needs only that wheel and the standard library. It runs offline without installing packages, compiling code or loading a user-supplied program.

~~~sh
python -I -B try_stages.py --size 4096
python -I -B try_stages.py --job month --unique --size 4096
python -I -B try_stages.py --bundled --rounds 2 --json stages.json
~~~

The default example uses distinct event records. Many events fall on the same day. The first step extracts the date and the second formats its ISO week, including the ISO year. For example, 2019-12-30 belongs to `2020-W01`. Repeated dates can share that second calculation.

Try `--unique` for distinct synthetic dates. Choose `--job month` for a cheap `YYYY-MM` projection. Combining these options shows the cost of checking for reuse when the intermediate dates never repeat. Default sizes are 16, 4,096 and 65,536 records. Use `--size` with one or more distinct sizes from 1 through 100,000.

## Use local event data

~~~sh
python -I -B try_stages.py --file events.tsv --json local-results.json
~~~

Provide an ASCII `.tsv` file with 1 to 100,000 records and no header, blank lines or byte order mark. Each line has exactly a valid Gregorian `YYYY-MM-DD` date, **one literal tab**, then an event ID of 1 to 96 printable ASCII characters without spaces. IDs may repeat. Use LF or CRLF endings. The final newline is optional.

~~~text
2019-12-30	E001
2020-01-02	E002
2019-12-30	E003
~~~

Each worker reads the entire file in order. Keep it unchanged during the run. `--size` and `--unique` apply only to generated data. Local rows are data only. The tool never uploads or writes them. File names can be visible in command lines. Optional JSON omits paths, rows, labels and comparison digests. It includes counts and timing observations, which can still be sensitive. The output path must be unused.

## Read the comparison

Each observation runs a fresh `-I -B -S` Python process. **Direct** uses `tuple(map(finish, map(prepare, items)))`. **Dictionary** uses a new one-pass lookup keyed by date. **map_stages** uses the portable API. Add `--bundled` to run **map_stages_bundled** from a matching native wheel. Missing native support stops the run.

**Launch** starts before spawning Python and ends when the parent receives a result-ready signal. It includes reading or making events. **Inner** begins with the events ready, immediately before dispatching the operation and importing Speedups where applicable. Both include the whole computation. Installation, locating the installed wheel, checking every answer, transferring diagnostics and process exit are outside both clocks. Operating-system caches can be warm.

Read `direct/x` and `dict/x` as the reference median divided by the method median. Above one favors the method. W/T/L counts paired wins, ties and losses against each reference before rounding. A few observations can be noisy. Repeat on a quiet machine and check both references.

One round balances positions and ordered neighbors. Three methods use six orders, or 18 launches per size. Adding the native method uses four balanced orders, or 16 launches per size. `--rounds` defaults to one. `--seed` starts at 73 and advances by one per round, changing order and synthetic date offset. `--timeout` defaults to 120 seconds per child including verification.

After signaling readiness, every worker independently reconstructs the expected labels in order. The parent checks that inputs and answers agree across processes. Inconsistent data, wrong answers, invalid dates, failed imports and timeouts stop the comparison before it writes JSON.

## Test the tool

The separate test file uses synthetic events, mock installations and artificial clock readings. It needs no wheel or live measurements.

~~~sh
python -I -B -S -bb test_try_stages.py
~~~
