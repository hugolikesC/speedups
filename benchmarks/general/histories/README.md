# Replay a source file as it changed

Suppose a tool receives a whole source file on each save. Does
[SnapshotReducer](../../../docs/revisions.md) save enough rescanning
to justify matching pieces of the previous version? If the tool shows
eight hotspots, how much work goes into finding changed scores before
[TopK](../../../docs/ranking.md) can use them?

This replay uses the public [source history](../../splices/project/README.md)
already in the repository. It needs no Git history, network or new data.
Only the technical file `tools/verify.py` is selected. The program
reconstructs its 58 versions, checks each full digest and treats the
bytes solely as input. It executes no historical source. Recordings
contain counts, timing fields, digests and generic runtime labels.
They omit source text, vocabulary strings and commit metadata.

## What to compare

- For the linefeed count and keyword census, every method starts with
  the complete bytes. The reducer has to find reusable regions itself.
- For ranking, start with **complete**. These durations include
  extracting every score from the file. Then compare **supplied** to
  see what happens when another component already supplies edits.
  The discovery tables show score extraction and change detection
  separately. Read the [plan](PLAN.md) for exact definitions.
- The vocabulary uses just the first version's 176 distinct name-like
  words. Across 57 transitions it has 447 replacements and at most
  26 changes per transition. The 128 fixed row positions have 1,190
  replacements, a peak of 120 and 21 unchanged batches. The leading
  eight IDs change on 35 and 29 transitions respectively.

The two score tables are small. Simple sorting, heap selection or
a native byte count can be cheaper. Neither callback byte counts
nor a favorable result on supplied edits establish a gain when a
caller has only full snapshots.

## Offline commands

Run from this directory in a trusted checkout. The toy and replay
checks use only the Python standard library and local package code.
Set the commands to your local interpreters.

~~~sh
py13=python3.13
py15=python3.15
export PYTHONHASHSEED=280173
python3 -I -B -S -bb check.py
"$py13" -B trial.py --verify py313.json py315.json
"$py13" -B trial.py --replay py313.json
"$py15" -B trial.py --replay py315.json
"$py13" -B tables.py
~~~

The standalone check tests boundary splits, one-at-a-time consumption
and all real replies with simulated ticks. Verification checks the
source manifest, reconstruction, references, callback counts, schedules
and clock fields. Replay also runs every method once without clocks.
These checks cannot prove how the recorded times were obtained.

To create new recordings from a clean copy, keep the original fixture
intact and use new output paths. Do not use `-I`, `-E` or `-O` for
measurements. Run the following commands sequentially.

~~~sh
"$py13" -B trial.py --freeze
"$py13" -B trial.py --check
"$py15" -B trial.py --check
"$py13" -B trial.py --measure --out py313.json
"$py15" -B trial.py --measure --out py315.json
"$py13" -B tables.py --out RESULTS.md
~~~
