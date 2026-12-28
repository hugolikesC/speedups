# Editable byte views with eager column updates

The submitted method transfers well to overlapping windows of independent
records. Its advantage can disappear when edits split a window into many
tiny dirty runs. Each run needs Python dispatch and byte searches even when
the transform itself is a single integer operation.

The challenger builds a packed column on its first request covering at least
one eighth of the rows. Smaller cold reads use a direct map. A partial write
updates each open column immediately, visiting short patches once for both
modes. Immutable columns become writable on the first partial edit. Once
both columns exist, the editable row directory is unnecessary. A full frame
replacement discards both columns and uses the replacement tuple directly.
Every reply remains immutable.

| Workload | Replies | Direct rows | Submitted rows | Challenger rows | Submitted searches |
|---|---:|---:|---:|---:|---:|
| Six overlapping jobs, both seeds | 272 | 129561 | 9513 | 9770 | 1239 |
| Full frames, both seeds | 56 | 10752 | 10752 | 10752 | 112 |
| Alternating bitmap rows | 18 | 4608 | 2560 | 2560 | 4116 |
| Offscreen text writes | 34 | 288 | 256 | 4352 | 36 |

Counts come from an independent replay of row evaluations and dirty runs.
The challenger needs no dirty searches but pays for eager updates, cold
columns, and 8,704 bytes copied into writable storage across the six
overlapping jobs. The alternating-row test isolates search overhead at equal
row counts. Offscreen edits expose the opposite tradeoff. Eager repair
repeatedly evaluates unseen text in both modes. Both designs require fixed
positions and row-local functions. These counts alone cannot rank runtimes.

Run `python3 -B check.py /path/to/trial.py` to compare every ordered byte
string and its type against a scalar reference, including retained replies.
