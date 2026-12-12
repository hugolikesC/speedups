# Live football standings

Sixteen pools of four teams are playing the last round of a tournament at the same time. Each pool has its own table. Team A1 plays A2 and A3 plays A4 in pool A, with the same fixture pattern through pool P.

Each board has 160 named fields. Every pool shows two scorelines, plus the points and provisional place of each team. A single live score can affect at most seven fields, all in its own pool. These are one scoreline, two points totals and four places.

## The feed

`app.case(seed)` returns `(initial, nodes, targets, names, frames)`. Each pool occupies 16 input slots. The first 12 contain points, goal difference and goals scored for each team after two rounds. Those records come from four generated fixtures. The last four slots hold live goals in team order. All matches start at 0–0 and count as provisional draws.

There is one opening board followed by 90 one-minute polls. A private random generator assigns 88 confirmed goals to sides and minutes. Three more goals appear provisionally and are cancelled two minutes later. Each poll replaces the affected goal counts with absolute values. Events can coincide and quiet minutes still request a full board.

| Seed | Boards | Unchanged since previous poll | Largest edit in slots |
|---|---:|---:|---:|
| 1 | 91 | 30 | 4 |
| 2 | 91 | 25 | 4 |

## Standings and direct calculation

A win earns three points and a draw earns one. Rank by descending points, goal difference and goals scored, then by ascending team number. The graph shares each pairwise comparison between the two teams. Start with the team's original place, subtract one for every earlier team it passes and add one for every later team that passes it. This counts exactly the teams ahead plus one.

`app.direct(initial, names)` builds an independent display. Its `apply(edits)` method updates the inputs, rebuilds each pool and sorts the four records once. A stable sort preserves team order on exact ties. The constructor sorts the field labels once in raw string order. Each call produces a fresh list of label and value pairs. Both fields are scalars, so the compact JSON encoder can omit cycle checks. The answer is ASCII bytes with one final newline. No earlier output is reused.

## Reproduction and limits

Use Python 3.10 or newer and the standard library.

```sh
python3 -B -bb check.py
```

The checks fully traverse all 384 nodes for every poll and compare exact bytes with the direct implementation. They also verify input locality, score corrections, tie breaks, retained answers, independent displays and name ordering before JSON escaping.

This synthetic tournament has 256 input slots, fixed teams and no common clock field in the output. All scores in the two draws have one digit per side, so the boards stay at 2,946 bytes each. A separate hand-scored check includes a two-digit score. It omits postponements, disciplinary adjustments and rules comparing teams from different pools. The fixed schedule and small local tables matter when interpreting results.
