# Multilingual screens

These two synthetic interfaces ask for text on the visible screen. A café
kiosk keeps the same language across many redraws. A train board preview
switches language every frame. With seed 1, the answer changed on 452 of
8,280 repeated café questions and 12,489 of 13,440 repeated rail questions.

`workload.cases(seed)` returns two samples. Each contains initial inputs, the
question count, a pure `compute(q, read, ask)` function and a list of frames.
Apply each frame's edits before answering its tuple of requests in order,
including duplicates. An empty tuple still carries edits.

Slot zero selects English, French or Canadian French. Each phrase has three
slots in that order. Canadian French falls back to French and then English,
independently for each phrase. A missing translation is `None`. An empty
string suppresses text even when a fallback exists. The selected locale
controls formatting whichever translation supplies the words.

## Café menu

Three pages show eight drinks each in three sizes. Each redraw requests
titles, order buttons and accessible labels, then repeats two fields for
the selected item. The sizes share one stock band per drink. A sale often
leaves that band unchanged. Sold-out buttons skip the price, so a price
edit can first become visible on restocking.

The opening sequence adds a Canadian French override identical to the
current fallback. A French edit arrives while the screen is hidden.
Removing the override should expose the new French text. The sample has
142 inputs, 343 questions and 120 frames.

## Rail preview

A preview tool renders a panel of 32 departures in all three locales
before moving to the next panel. It asks for headlines, tracks, statuses
and announcements. A ticker repeats two cells. Rows share translated
place names, clock rules and track labels. A cancelled train's track is
`None`. One such train changes track off screen and returns five minutes
late. The sample has 448 inputs, 418 questions and 108 frames.

## Verification

Run with Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

The check builds each screen independently from raw inputs. It compares
the type and value of every answer against a fresh recursive evaluation.
The reached count includes each question once per frame across all
requests and their dependencies. The check also verifies hidden questions
after recording this count. A revisit compares a requested question with
its last appearance on any earlier frame, counting it once per frame.

| Case | Seed | Requests | Reached | Changed revisits / revisits |
| --- | ---: | ---: | ---: | ---: |
| Café | 1 | 8,732 | 13,740 | 452 / 8,280 |
| Café | 2 | 8,732 | 13,782 | 428 / 8,280 |
| Rail | 1 | 14,040 | 17,226 | 12,489 / 13,440 |
| Rail | 2 | 14,040 | 17,253 | 12,665 / 13,440 |

The numbers describe answer stability. They give no timing or cache hit
rate. The examples use fixed display conventions, integer cents and local
clock minutes. They omit layout, translation services and time zones.
The rail language cycle models translation review and would overstate
language changes during a typical passenger session.
