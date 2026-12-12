# How often did shared byte search help?

**Native forward containment was faster on 322 of 384 generated queries.**
Shared search won the other 62 and cut the sum of per-query medians from
23.365 to 19.811 ms. That apparent 1.179× speedup depends heavily on a
few expensive late hits. The median query took 11.8% longer with shared
search. Only seven queries beat both native directions.

For ordinary short source files, the measurements give little reason to
replace `token in data`. Shared search makes more sense when checking a
large buffer, a hit near the far end is plausible, and its direction is
unknown. If hits cluster near the end, test native `rfind` first.

## Frozen comparison

[followup.py](followup.py) uses the published `covered.contains` at
`df10f2f4d103fcb7043e323c74b4738148cfdd09`. It checks the source
SHA-256 before loading that code and calls the default function unchanged.
The initial and maximum block sizes are 32,768 and 262,144 candidate
starts with equal weights. The controls are `token in data` and
`data.rfind(token) >= 0`. Every method answers the same existence query.

Before timing, a fixed seed selects positions for four distinct log
replicas, four sizes, four marker lengths and six patterns. Each size
and token group is materialized before its measurements. Early hits are
uniform over the first 5% of legal starts. Late hits mirror those positions.
Central hits are uniform over the middle 10%, and uniform hits cover the
entire range. Absent queries have zero matches. Frequent queries have
one every 1,024 bytes from a randomized first position. The markers are
a punctuation byte, `WARN`, `status=503` and a generated 64-byte trace
label. The generator checks actual counts and positions. Token length
and content vary together, so the length rows describe these markers.

One preferred direction is selected by the lower sum of native medians
over a whole workload. This gives the fixed baseline hindsight about
the workload mix. It cannot choose a direction per query. All synthetic
subgroups use the same forward baseline. The two source workloads choose
independently. A win means a strictly smaller median, even for a tiny
difference. Of the synthetic queries, 58 won by more than 5%, 242 lost
by more than 5% and 84 were within 5%.

## Measured totals

Times are sums of query medians in milliseconds. The second-to-last
column exceeds one when shared search wins overall. The last column is
the largest individual slowdown against the specified fixed direction.
The position, size and marker rows regroup the same 384 queries.

Mix | N | Front ms | Back ms | Shared ms | Fixed | Shared wins | Fixed / shared | Worst shared / fixed
---|---:|---:|---:|---:|---|---:|---:|---:
Synthetic | 384 | 23.365 | 38.577 | 19.811 | front | 62 | 1.179× | 11.86×
early | 64 | 0.158 | 12.225 | 0.259 | front | 0 | 0.610× | 10.59×
late | 64 | 8.020 | 0.270 | 0.711 | front | 40 | 11.285× | 1.45×
central | 64 | 3.904 | 6.386 | 7.063 | front | 2 | 0.553× | 11.86×
uniform | 64 | 3.712 | 7.014 | 3.854 | front | 15 | 0.963× | 7.48×
absent | 64 | 7.545 | 12.661 | 7.874 | front | 5 | 0.958× | 8.94×
frequent | 64 | 0.028 | 0.019 | 0.050 | front | 0 | 0.547× | 3.82×
4 KiB | 96 | 0.069 | 0.083 | 0.070 | front | 2 | 0.983× | 1.16×
64 KiB | 96 | 0.591 | 1.020 | 0.655 | front | 10 | 0.902× | 11.86×
512 KiB | 96 | 4.508 | 6.938 | 4.080 | front | 21 | 1.105× | 7.48×
2048 KiB | 96 | 18.197 | 30.536 | 15.006 | front | 29 | 1.213× | 10.59×
Token 1 B | 96 | 0.831 | 15.741 | 1.398 | front | 9 | 0.595× | 11.86×
Token 4 B | 96 | 6.386 | 4.984 | 4.603 | front | 24 | 1.387× | 2.82×
Token 10 B | 96 | 15.376 | 16.741 | 13.087 | front | 16 | 1.175× | 2.93×
Token 64 B | 96 | 0.773 | 1.111 | 0.723 | front | 13 | 1.068× | 3.01×
Joined Python files | 24 | 4.219 | 5.599 | 4.117 | front | 3 | 1.025× | 2.70×
All individual files | 24 | 29.882 | 29.420 | 30.059 | back | 6 | 0.979× | 2.72×

The late group saved 7.309 ms against forward containment. Excluding that
group as a sensitivity check gives 19.100 ms shared versus 15.346 ms
forward. Native reverse search alone took 0.270 ms on the late group
versus 0.711 ms shared.

The largest relative synthetic loss was a one-byte marker at offset
33,285 of a 64 KiB input. Shared took 25.573 µs and forward took 2.156 µs.
The largest absolute penalty was 483.708 µs for a ten-byte marker near
the center of a 2 MiB log, 959.396 µs shared versus 475.688 µs forward.
Near the center, starting from both ends can cover nearly the whole
buffer before finding the marker.

## Public Python source

A read-only Git archive at `e28835cc2b0d0aa1d36b77d0e83bac28f60967a6`
supplied 387 regular Python files totaling 3,008,527 bytes. The preselected
24 literal terms include common syntax, imports and exception names.
Three were absent, three occurred fewer than ten times, and 18 occurred
at least ten times. The archive source is treated solely as bytes.

- **Joined files.** Joining the files in path order with a newline
  produced a single 3,008,913-byte buffer. The terms contain no newline
  and cannot cross files. Shared won 3 of 24 against forward containment,
  and none against both native directions. One term, `FileNotFoundError`,
  saved 489 µs versus the 102 µs net gain for all terms combined. Reverse
  search took just 1.125 µs for that term, compared with 10.542 µs shared
  and 499.743 µs forward.
- **Individual files.** Each timed request produced one boolean per file
  for a term. Of the 387 files, 385 fit the direct shortcut. Shared won
  6 of 24 batches against the preferred reverse direction and one against
  both directions. Its 30.059 ms total also exceeded forward containment
  at 29.882 ms. The largest penalty against reverse was for `if __name__`,
  2.040 ms shared versus 0.749 ms reverse.

## Reproduce

Use Python 3.9+ and a local checkout containing both Git commits. From
the published lab directory run the following commands.

```sh
python3 -B followup.py --report result.json
python3 -B followup.py --repo ../.. --json > local-result.json
python3 -B followup.py --report local-result.json
```

The first command reads the [saved timings](result.json) without Git.
A rerun uses `git archive` without extracting files. Only the
digest-verified implementation is executed. The fixture and order seeds
are 98234177 and 18257021. The recorded run used Python 3.15.3 on an
arm64 Mac. Each method had one warm-up, followed by 12 trials using all
six execution orders twice in a shuffled sequence. All answers were
checked against native forward containment.

Small 4 KiB or frequent queries average 32 calls per trial. Other 64 KiB
queries average four, larger synthetic queries one, and joined source
queries three. A file batch visits each file once. The scalar timing
includes the call and boolean check. File batches include building the
tuple of answers and check it outside the timer. Data generation, reading
the archive and joining files are excluded. This is a warm in-memory
comparison on a shared machine. Submicrosecond differences and the
source totals near parity can easily change on another run.
