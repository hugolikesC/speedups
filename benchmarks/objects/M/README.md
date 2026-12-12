# Rhythm game score overlay

`records.cases(seed)["rhythm-leaderboard"]` returns 192 complete dictionaries
for a fictional 16-seat arcade round. The display refreshes every eighth
note. The chart title, seats and tap histories are synthetic.

Each snapshot starts with the chart, note number, notes remaining and
leader. Fields for each seat follow in scoreboard order. A key such as
`p03.score` always belongs to seat 3, even when that seat moves. Ranking
uses descending score, then descending combo length, then ascending seat
number. The display can read the groups in insertion order.

A tap within 64 milliseconds of the beat earns
`100 - abs(offset_ms) + min(20, combo // 4)` points after increasing the
combo. Taps within 20 milliseconds also count as perfect. A miss earns
zero points, clears the combo and leaves a null timing offset. Each seat
shows its rank, score, gap to the leader, latest points, combo, perfect
count and timing offset.

Two temporary fields change the set of keys. A seat that moves gets a
signed `move` value, positive for a climb. Every 16 consecutive hits
produce a one-note `flash` such as `32× combo`. The chart title includes
quotes and accented text, so compact UTF-8 output also exercises escaping.

## Check

Run `python3 -B -bb check.py` with Python 3.10 or newer. The check replays
scores from timing offsets and reconstructs every field in order. It also
checks the compact UTF-8 bytes across fresh generations and parses the
result as ordered pairs.

| Seed | Fields | Integers from −255 to 255 | Changed values under shared keys | Key set changes | Rank order changes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 23,256 | 17,532 | 17,879 of 22,583 | 190 | 168 |
| 2 | 23,202 | 17,329 | 17,668 of 22,551 | 191 | 162 |

Changes compare 191 adjacent pairs of snapshots. The workload models
the score feed only. It omits audio playback, device input and rendering.
