# Checking editable label roll reports

A print queue has jobs that either allow a roll change midway or must stay intact. State counts occupied slots on the current roll. An intact job that cannot fit discards the unused slots and starts a fresh roll. Blank jobs do nothing. The report counts printed labels, fully consumed rolls and discarded slots. It records the first and last nonempty job, including its absolute queue position, size, intact flag and ending state.

With five slots occupied on a ten-slot roll, three intact jobs of six labels each discard five slots, then four and four. They finish with six slots occupied. Allowing splits instead fills two rolls and ends with three occupied slots.

## Independent checks

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with reviewed files. The script compares each implementation to a separate calculation after every request, checks exact types and rechecks retained answers. Job and report objects forbid comparison and hashing. A blank report uses `None` as the join identity.

The reference prints one label at a time for ranges. For repeated intact jobs it counts what fits on the current roll, the complete groups followed by a roll change and the final group. This also covers the maximum count of 2⁶³−1. Counts through 128 receive a second check by literal replay.

The ordinary queue mixes range reports, repeat estimates, corrections and cache clearing. The adversarial sequence crosses uneven page cuts, revisits an interior split, fills the exact reply cache and alternates partial and whole reads after duplicate edits. It changes every page, clears summaries and edits again. Separate cases exercise single-page blank reports and 255 versus 256 incoming states.

| Scenario | Queries | Repeats | Replacements | Clears |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 64 | 32 | 11 | 2 |
| Adversarial | 622 | 151 | 30 | 6 |

Both implementations matched all 918 requests per engine in these checks. The report distinguishes the ends of a sequence but can miss interior permutations that preserve those ends and all totals. Alternating incoming states can also evict cached work even when the answers agree. These cases do not measure resource costs.
