# Editing a guide and a multilingual dashboard

`cases.py` generates two independent, synthetic edit journals in memory.
Use Python 3.10 or later with the standard library.

```sh
python3 -B check.py
python3 -B check.py --seed 41 --timings
```

For an integer seed, `cases(seed)` yields two tuples of
`(name, evaluate, initial, frames)`. Start with a copy of the initial
dictionary. Apply each frame's entire delta before rendering its request list.
A value of `None` deletes a key. Call `evaluate(request, state.get)` for each
position in order, retaining duplicates and empty frames.

## Two patterns of change

**o-includes** renders 16 garden walks. The title appears in two places.
Each page selects an area, the area selects a live or draft visitor card,
and a nonempty notice brings in a shared label. The first switch selects an
identical draft. Editing the old card then has no effect. Editing the draft
changes four pages. Later edits include local text revisions and a site-wide
rename. This renderer uses fixed-depth HTML fragments and escapes text.

**o-catalog** previews a print dashboard in eight regional locales. Each
message tries a regional translation, one configured parent and a default.
Only strings qualify. Unapproved bytes fall through, an empty string hides
the label and an absent translation yields `None`. A literal `{count}` reads
a live counter. Integers from 0 through 999999 render as digits and other
values render as `?`. Seven counters receive updates per editing step.
The selected card appears on the board and in a detail pane. Restoring the
parent between editing sessions happens in a frame with no requests.

## Checking the workload

The checker compares every answer and type with independent renderers over
rebuilt snapshots. It probes repeated reads, changing dependencies, removals,
HTML escaping, typed overrides and fallback cycles. This example used seed 41
on CPython 3.15.3 on macOS arm64.

| Journal | Frames | Requests | Changed on return | Direct CPU ms |
| --- | ---: | ---: | ---: | ---: |
| o-includes | 57 | 912 | 85 / 896 | 2.953 |
| o-catalog | 50 | 4,072 | 2,312 / 3,936 | 2.792 |

The change count compares each ID once per frame with its last visible value,
excluding first appearances. Equal output can conceal a change in dependencies.
Direct times are medians of seven replays after verification. Timing includes
copying the initial state, applying edits and building all result lists.
Generation and checking are outside the timer. These journals assume edits
are already available and cover neither file monitoring nor a general template
or translation engine.
