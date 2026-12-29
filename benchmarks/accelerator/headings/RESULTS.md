# Held-out results for the heading scanner

**DL** was the only [development choice](DEVELOPMENT.md). Both paired medians exceed one on the held-out pages.

Each fresh process indexed 2,003 pages covering 10,231,623 UTF-8 bytes and 7,584 headings. 2 pages have no headings. The clock includes source compilation, first imports, regex setup, scanning and the ordered result. Interpreter startup, input loading and validation are outside the clock.

For each round, divide Reference time by the entry time. Above one favors the entry. W/T/L counts wins, ties and losses before rounding. The range spans all completed rounds for a complete arm. Ranks come from development. A dash marks an unavailable or inapplicable comparison. See the [plan](PLAN.md) and [guide](README.md).

## CPython 3.13.18

| Arm | Rank | Complete | Median ns | Range ns | Paired median | Ratio range | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reference | — | 12/12 | 17360791.5 | 17189459–19518375 | — | — | — |
| DL | 1 | 12/12 | 12883791.5 | 12759125–13193833 | 1.35069 | 1.32023–1.51824 | 12/0/0 |

## CPython 3.15.3

| Arm | Rank | Complete | Median ns | Range ns | Paired median | Ratio range | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reference | — | 12/12 | 16923229 | 16844792–24127458 | — | — | — |
| DL | 1 | 12/12 | 11886708.5 | 11810417–12646375 | 1.42498 | 1.34262–2.01527 | 12/0/0 |

## Qualification and failed calls

Every arm passed both synthetic probe runs and all scheduled calls in this stage.

These measurements cover a fixed repository on one arm64 Mac. The split prevents identical page contents from crossing panels, but documents can still share templates. The results do not predict a gain on other repositories.
