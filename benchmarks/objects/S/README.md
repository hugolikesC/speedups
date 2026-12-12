# Futsal match feed

Run `python3 -B check.py` with Python 3.10 or newer. The single entry in `records.cases(seed)` is `futsal-match-feed`, a list of 220 independent dictionaries. Each is a complete card from a fictional French-language league feed. All names, identifiers, fixtures and scores are synthetic.

Twelve teams play a single round robin over eleven matchdays. Each day starts with six scheduled fixtures across two courts. One match moves to a reserve slot at noon on the same court. The scorer publishes half-time and final updates in kickoff order. The calendar then republishes the noon final with fixture details first. These last two dictionaries compare equal, yet preserving insertion order gives different JSON bytes.

Before kickoff the score fields contain explicit nulls. Only the rescheduling notice includes the original time and a two-line explanation. One featured game per day carries a channel label. Only finals have a winner field, which is null for a draw. The live flag is a boolean. Scores and court numbers are plain integers. Scores come from six independent chances per team per half, each with a one-in-five chance of a goal.

The fixture ID stays fixed through rescheduling. A simulated importer reads unsigned serials through a signed 64-bit field. The starting serial deliberately puts the rollover in the middle of the season, reaching both signed endpoints. This is a boundary test. Use publication order for chronology.

| Seed | Records | Fields | Ordered key layouts | Compact UTF-8 bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 220 | 2,338 | 10 | 45,042 |
| 2 | 220 | 2,336 | 10 | 45,029 |

The checker verifies unique pairings, home balance, court use, stable identifiers, score progression, optional fields and ordered JSON round trips. It checks exact Unicode text, including a decomposed accent, embedded quotes and an emoji. Totals use compact UTF-8 without a delimiter, sorting or normalization. Generation draws from a private `Random(seed)`. This workload models one publication pattern and makes no performance claims.
