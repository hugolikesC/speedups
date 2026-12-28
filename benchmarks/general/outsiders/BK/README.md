# Viewer compatibility for progressive drawings

This application uses the BK `peak` interface. A drawing editor exports a
sequence of commands for progressive playback. At each checkpoint the editor
shows the oldest viewer revision that can replay the file from the beginning
through that command. It returns the complete sequence of requirements for
the original file and after each edit.

Each byte records the minimum supported revision for one command. The
initial state is the revision needed for the file header. Revisions run
from 0 to 15. A newer viewer supports every older command, every command
is mandatory and playback uses the complete prefix. These assumptions
make the answer a running maximum. Optional features, independent extensions
and viewers that retire old features require a different model.

## Two editing patterns

Each path begins with a style command followed by four to fifteen geometric
commands. Common styles require older viewers. Occasional effects require
more recent revisions. The editor changes whole paths, so edit boundaries
follow the current drawing structure.

- **Ordinary** starts with 120 paths and applies 22 local edits. Each edit
  inserts, deletes or replaces a path, shifting later offsets as needed.
- **Adverse** starts with a 95-path imported layer between two unchanged
  groups of 12 and 14 paths. Each of 14 reimports replaces that layer with
  85 to 110 paths. Most of the file arrives again and little of the old
  output remains available for reuse.

The data model differs from a series of sensor readings. Version requirements
cluster by command type, and a single advanced style can determine the
compatibility of many later checkpoints.

## Specialist

The saved history is nondecreasing. After a splice, compare the new and old
revision requirements at the point where the unchanged suffix begins.
Equal requirements allow immediate reuse. For a higher requirement, binary
search locates the first old checkpoint at least that high. Fill the gap
with the new level. For a lower requirement, replay the underlying commands
until the first old value strictly above the old level. That rise identifies
a command that sets both histories to the same value.

For example, replacing the first requirement in 5, 1, 4, 6 with 2 changes
the history from 5, 5, 5, 6 to 2, 2, 4, 6. The old run of fives conceals
the requirement of 4, so the editor keeps the source as well as its history.

Short spans use a scalar scan. For longer spans the specialist searches for
revision levels from highest to lowest. The first occurrence of each level
settles the remaining interval up to the next higher requirement. At most
15 searches are needed per span. The method depends on a small ordered
alphabet. Long runs can still require extensive replay, and editing the
source and publishing full histories can each involve linear copying.

Run `python3 -B check.py /path/to/trial.py` with the BK trial. The checks
compare every output byte with a separate full replay for seeds 1 and 2,
all boundary state pairs, empty inputs, no-ops and changes of length.
