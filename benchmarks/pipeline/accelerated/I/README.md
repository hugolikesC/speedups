# Mixer levels and input status

These two synthetic feeds model dashboard traffic from a live audio console. Each snapshot contains every field. A reader can display any reply without seeing earlier snapshots.

Run the checks with Python 3.10 or newer and the standard library.

```sh
python3 -B -bb check.py
```

```python
from stream import cases

for feed, (names, frames, writer_factory) in cases(1).items():
    writer = writer_factory(names)
    first = writer.encode(frames[0])
    print(feed, len(first))
```

## Meter levels

Sixty-four channels each report peak and RMS in tenths of a decibel relative to full scale. The console refreshes 20 times per second for six seconds. Groups of eight channels share a changing level envelope. Each channel has its own gain and fluctuations. Peaks rise immediately, fall at most 1 dB per tick and stop at 0 dBFS. The RMS field models a smoothed display reading. The generator uses no audio samples.

`LevelWriter` accepts a tuple of plain integers from −10¹⁸ through 10¹⁸. It prepares a decimal format string with quoted labels and one `%d` for each value. One formatting operation and one ASCII encoding produce the whole report. There is no per-field change scan or stored previous output.

## Input status

Eight stage boxes each have 16 inputs. The feed refreshes twice per second for 72 seconds. Channels can show signal, quiet, muted or clip. The clip indicator holds for two seconds. One box loses telemetry for four seconds, when its fields carry JSON null.

`StatusWriter` accepts plain strings or `None`. It compares the incoming tuple with the previous one. On a change it checks groups of 16 adjacent fields in label order. It formats only the changed groups and joins all the groups into one immutable reply. Each writer retains its current values, group encodings, last reply and at most 16 quoted tokens including null. Other strings are quoted on demand. Scanning the groups adds work when most fields change.

## Format and checks

Each writer accepts 4 to 800 distinct plain string labels and a value tuple of matching length. Strings may contain up to 2,048 Unicode code points. Labels are sorted before escaping. Both feeds supply labels in sorted order, so the writers can skip permuting values. The constructor quotes labels with the standard library JSON encoder and doubles literal percent signs in the format. Each answer is a compact ASCII JSON array of label and value pairs followed by one newline.

| Feed | Seed | Frames | Changed slots between frames | Unchanged frames | Full output bytes |
|---|---:|---:|---:|---:|---:|
| meter-levels | 1 | 120 | 14,930 of 15,232 | 0 | 298,130 |
| meter-levels | 2 | 120 | 14,932 of 15,232 | 0 | 298,899 |
| input-status | 1 | 144 | 159 of 18,304 | 31 | 471,396 |
| input-status | 2 | 144 | 152 of 18,304 | 33 | 471,162 |

The byte totals include first replies and repeats. The checks compare every frame with `json.dumps`, repeat the sequence in reverse on fresh writers and exercise unsorted labels, percent signs, Unicode escapes, integer limits, status reversions and partial groups. The writers assume valid field types and fixed labels.
