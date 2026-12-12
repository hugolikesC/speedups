# Music queue and album directory

These two views use invented music metadata. Each call to `cases(seed)` yields the queue first and the directory second. Each view has its own fixed records for the run.

## Queue seconds

`e-queue-seconds` follows two plays of a shuffled 45-track playlist. Each of the 90 redraws shows up to two preceding tracks, the current track and enough whole upcoming tracks to cover the next 30 minutes. The transport bar asks for the current track again. Adjacent redraws share much of the queue.

Each request looks up a track’s cue points and rounds their difference to the nearest whole second, with halves rounded up. Cue points use quarter-second steps. The queue horizon uses the original durations, with no gaps or crossfades.

## Album cards

`e-album-cards` exports 600 releases in 25 pages of 24 cards. Titles sort by Unicode code point with the release ID breaking ties. Each ID appears once. A request scans the release’s track list in playing order and builds a small HTML card with escaped text, the playable track count, total playable minutes and seconds, and up to three playable titles. A release with no playable track returns `None`.

## Reproduction

Record generation, lookup construction, playlist order and page layout happen before evaluation. Neither evaluator stores computed answers. These streams omit playback, network access and changes to the catalogue during a run.

Use Python 3.10 or newer with the standard library.

```sh
python3 -B check.py
```

The checks reconstruct queue windows from cumulative durations, verify album order and independently calculate every answer. They also verify fixed digests of the requests and answers for seeds 325741 and 918353.
