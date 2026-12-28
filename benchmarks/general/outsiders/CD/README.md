# Editing a title opacity track

This application uses the `paint` operation from target CD. A position is
a frame in a short animation at 24 frames per second. Its grayscale value
is the opacity of a title, from 0 for transparent to 255 for opaque.
The export is one tuple containing every final sample in playback order.
The editor needs no intermediate results.

## Two editing sessions

Each seed produces a starting track for eight to ten shots of 72 to 120
frames each. Every shot has an entrance fade, a hold and an exit fade.
Both sessions start with this same track.

- **Ordinary** dims the track, then revises it shot by shot. Some shots
  get new timing and peak opacity across adjacent entrance, hold and exit
  spans. Local dimming keeps foreground details visible.
- **Adverse** represents a fine adjustment pass. Each drag deposits
  six to ten overlapping strokes, each six to eleven frames wide.
  All strokes give the existing opacity positive weight, so coverage
  planning has no replacement spans to exploit.

Here edits follow shot boundaries and hand movements through time.
The fades and holds form a sequence of adjacent pieces, with short
corrections layered over them. This differs from spatially occluding a
backdrop with opaque panes.

## Semantics and specialist

Each edit contains a start, exclusive stop, retained weight, intercept
and slope. At absolute frame i the target opacity is the floor of
(intercept + slope × i) / 256. Generated ramps round the slope upward in
fixed-point units so the final sample reaches its requested endpoint.
Weights range from 0 to 256. Blend the current value and the target with
weights summing to 256, add 128 and divide by 256 rounding down.
Rounding occurs after each edit. Each frame is independent.

`special` replays edits in order. It fills uniform replacements with a
slice, folds constant blend terms into one bias and steps a fixed-point
accumulator through sloped blends. A replacement ramp uses a range of
fixed-point values starting at the actual first frame of the edit.
The method includes the initial copy and final tuple conversion.
Its work is linear in track length plus edit count and total edited
span length. It can allocate a temporary list as large as the longest
span. It repeats work when a later edit replaces an earlier one.

Use Python 3.10 or newer. Run `python3 -B check.py /path/to/trial.py`
with the local CD module. The check uses a separate frame-by-frame
interpreter and compares all four implementations on both seeds,
empty spans, rounding ties, absolute-coordinate ramps and fragmented edits.
