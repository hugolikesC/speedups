# Skip the degree pass in an indexed pipeline

**Verdict — a useful niche optimization.** The online rule survives its stated
test against the best permanent dense index or a scan. Its degree pass can
always be removed under the same accounting. On 96 bulk imports that removes
10,752 of 26,496 routing units. On a wide telemetry panel, projecting the
source and buying a sparse directory adaptively cuts the combined routing
and source bill from 49,794 units to 2,816. Both results depend on the
workload and cost model.

Run `python3 -B independent.py` with Python 3.10 or later. Add `--details`
for the raw counters. The standalone implementation rebuilds each snapshot
independently by gathering products at their destinations. It checks the
entire saved sequence of immutable tuples, including the initial reply.
It verifies that no edit is fetched early and clears each submitted mapping
before advancing to the next one.
Additional tests include 256 continuations around purchase boundaries,
32 random pipelines, shared and distinct equal layouts, signed and repeated
links, cancellation, wide integers, empty stages and empty outputs.

```python
from independent import Stage, stream

row = Stage(1, ((1, 0, 3), (3, 0, -1)), lambda i, total: total)
edits = ({1: 4}, {0: 99}, {1: 2})
answers = stream([0, 2, 0, 1], [row], edits, "hybrid")
assert list(answers) == [(5,), (11,), (11,), (5,)]
```

## What can be changed safely

A fixed stage computes a pure integer function of the destination and a
weighted sum of its parents. Each edit supplies replacement integers. Accumulate
all changes to a sum before calling its function once. Integer addition makes
the order immaterial. By induction the new values equal a full calculation at
every stage. Propagate only changed outputs. Copy a changed final row into a
tuple in slot order and retain every requested reply, even between two edits
that cancel. Only directories are shared, by input width and identity of the
immutable link tuple. No directory needs updating when values change.

For a reached layout, let N count parents, E links, k changed parents and D
links from those parents. One dispatch plus E membership tests costs d = 1 + E.
One dispatch plus k bucket reads and D posting visits costs p = 1 + k + D.
Let c = min(d,p). Skip all metering and scan when k = N or k ≥ E.

**First change.** Once an index is owned, use it on every eligible
request. The original rule pays one choice, k degree probes and c. The revised
rule pays one choice and p. The saving is exact.

```text
k + c − p = min(k, E − D) ≥ 0
```

Purchase decisions stay identical. This weak dominance needs no prediction.
It assumes equally priced probes and bucket reads, and counts only routing.
The bulk trace changes one linked parent and 127 unused parents per import.
After 12 scans the original pays 128 extra probes on each of 84 imports.

## Fresh applications and controls

An audio guide draws 12 stops from 16,384 clips. Durations include a shared
introduction and repeated instructions. Four overlapping tours round up to
whole minutes. Adding one millisecond to the introduction, then restoring it,
must give (24, 12, 10, 6), (25, 13, 11, 7), (24, 12, 10, 6). Edits also move
time between two clips at one stop, revise unused recordings and change a
repeated clip. All 129 replies matter.

A telemetry panel sums m selected channels out of m². Each of m edits changes
a different selected channel. The short traces stop at nine and six edits.
The two cliff cases change only a disconnected parent. The full sweep replaces
all 128 inputs to an identity stage 16 times.

| Routing units | Scan | Eager dense | Online | No probes | Eager sparse | Capped | Balanced | Best dense | Best either |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Audio guide | 12,592 | 35,398 | 12,830 | 12,803 | 2,774 | 3,633 | 3,418 | 11,990 | 2,572 |
| Panel, m = 128 | 16,512 | 33,920 | 16,768 | 16,768 | 1,538 | 2,555 | 2,174 | 16,512 | 1,410 |
| Stop at nine | 1,161 | 33,325 | 1,179 | 1,179 | 1,062 | 2,079 | 1,698 | 1,161 | 1,053 |
| Stop at six | 774 | 33,310 | 786 | 786 | 1,050 | 787 | 1,686 | 774 | 774 |
| Bulk imports | 24,672 | 26,496 | 26,496 | 15,744 | 14,210 | 15,745 | 15,619 | 14,112 | 14,112 |
| Cliff, N = 256 | 1,161 | 1,060 | 2,068 | 2,067 | 545 | 2,068 | 1,181 | 1,042 | 536 |
| Cliff, N = 257 | 1,161 | 1,062 | 2,070 | 2,069 | 545 | 1,562 | 1,181 | 1,044 | 536 |
| Full sweep | 2,064 | 2,848 | 2,080 | 2,080 | 3,106 | 2,080 | 2,080 | 2,064 | 2,064 |

The dense index costs B = 2N + 4E. Charge for creating and releasing every
bucket, plus a traversal, bucket access, append and eventual reference release
per link. A competing dictionary builds only U occupied buckets. Its bill is
b = 4E + 4U + 2. The per-link charges remain the same. Each occupied key needs
a bucket, insertion and two releases for key and bucket. The dictionary itself
costs two units to create and release. A missing lookup yields no postings.
Eager sparse builds at setup and skips degree probes.

For the panel with m ≥ 4, k = D = 1 and E = U = m. The original price
2m² + 4m keeps online scanning throughout. It pays m(m + 3) against eager
sparse's 12m + 2. The ratio grows without bound even with every edit relevant.
The original guarantee explicitly limits the available index representation.

## A stronger baseline and the cost of copying input

Both panel methods above copy m² source slots. This common cost hides the
asymptotic routing gain. When only final tuples are observable, collect the
source values read by the first stage during its ordinary setup pass. An
unreferenced key can never influence any answer. Ignore edits to those keys
after one lookup. With no stages, keep the whole source. This requires a
stable random-access input during construction and fixed links. It would
fail if callers also requested arbitrary source values.

`trim` combines that projection with direct scans. `project` makes the same
projection and builds sparse directories immediately. `hybrid` applies
balanced buying to the projected changes. To the routing charge add two
units for source container creation and release, 2N for copying and releasing
the ordinary source slots, or E first-stage dictionary writes and 2U key and
value releases for projection. Add one lookup per supplied edit and one
source write per retained change. All methods still read all edits. These
totals are partial work counts. Projection can also avoid difference-map
entries and whole waves, so the original hindsight comparisons apply only
to methods with the original change sets.

| Routing plus source handling | Scan | Online | Eager sparse | Trim | Project | Hybrid |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Audio guide | 45,658 | 45,896 | 35,840 | 11,564 | 3,250 | 3,894 |
| Panel | 49,538 | 49,794 | 34,564 | 17,154 | 2,180 | 2,816 |
| Stop at six | 33,556 | 33,568 | 33,832 | 1,172 | 1,448 | 2,084 |
| Bulk imports | 49,762 | 51,586 | 39,300 | 37,570 | 14,916 | 16,192 |
| Cliff, N = 256 | 1,693 | 2,600 | 1,077 | 141 | 659 | 141 |
| Full sweep | 6,418 | 6,434 | 7,460 | 6,546 | 7,588 | 6,562 |

Panel costs become 3m² + 5m + 2 online, m² + 6m + 2 with trimmed scans and
17m + 4 with projected sparse routing. Common setup still visits m links
and evaluates one destination. Updates accumulate m active contributions,
make m destination calls and return m + 1 individual scalar snapshots.
Ignoring input creation is appropriate when the source already exists.
Constructing a new dense input specifically for each run would itself take
quadratic work. A caller that already knows the selected range could test
membership arithmetically. In the cliff cases trimmed scans avoid every wave.
Hybrid also avoids building there. The six-edit panel shows the risk of buying
on the last request. On the full sweep plain scans win.

For the audio guide, online spends 128 on construction and releases, 11,975
on traversal and 727 on policy. Project spends 832, 1,734 and 160, keeps 73
source entries and makes 128 source writes instead of 144. Both read 152
edits. Shared setup performs two registry reads and two inserts, visits 122 links
and evaluates 16 destinations. Updates process 1,414 active links, check 646
touched sums, evaluate 614 changed sums and copy 260 output slots including
the initial reply. All methods retain two integers per destination. Temporary
changes scale with affected slots. The test retains every reply for checking.

## Buying under uncertainty

For each layout, sum c and r = d − c over its requests to obtain C and R.
With free decisions, hindsight costs C + min(R,B) for dense and C + min(R,M)
for either representation, where M = min(B,b). A permanent directory can
always be bought at the first request. The comparison has no eviction or
memory cap.

The original online rule sets T = B. Before purchase keep S, the accumulated
missed savings r. Buy before the first eligible request with S + d − L ≥ T,
where L = 1 + k on eligible requests and L = d on bypasses. Otherwise scan
and measure D to compute r. The two new buying rules skip the degree pass.
They decide the format once, on the first scan with positive r. No earlier
purchase was possible because all thresholds exceed E for a reached layout.
No count of U is needed before construction.

- **Capped** sets T = min(B, 8E + 2) and chooses sparse when N > 2E.
  The actual price P is at most T. This preserves twice dense hindsight.
- **Balanced** sets X = 4E + 4 and Y = floor(√(32E²)) + 3. If B ≤ Y, choose
  dense and T = X. Otherwise choose sparse and T = Y. This exchanges the
  dense guarantee for a bound of 1 + √2 against either format. The six-edit
  panel shows the tradeoff. Balanced buys on the last request and exceeds
  twice dense hindsight.

Here is the argument. Write h for cost beyond c on an owned request, or
beyond d on a rental. One choice plus D tallies costs at most c. On the
format decision add one more unit, still at most c since r > 0 and k ≥ 1.
Balanced uses one integer square root on that decision. On purchase and
later eligible requests h = 1 + p − c ≤ L ≤ c. Bypasses pay just one.
Thus the sum H of these overheads is at most C.

Without a purchase R < T and the bill is at most 2C + R. With a purchase
on request j, the previous S < T and the bill is C + S + P + H. This is
at most 2C + T + P. Another bound follows from T ≤ S + dⱼ − Lⱼ and
H ≤ C − cⱼ + Lⱼ.

```text
C + S + P + H ≤ 2C + 2S + rⱼ + P − T ≤ 2(C + R) + P − T
```

For capped, use the first purchase bound when R ≥ T and the second
otherwise. The result is at most 2(C + min(R,T)). Since T ≤ B and T ≤ 2M,
the factors are two against dense and four against either. Four is sharp.
With m ≥ 11 links all from one parent, change a disconnected parent nine
times. At N = 2m, capped buys dense on request nine for a total of 16m + 20
against 4m + 24 with either format in hindsight. One extra unused slot
switches capped to sparse and the total to 12m + 26.

For balanced let a = √2. A positive saving requires N ≥ 2 and U ≥ 1.
Then X ≤ M, Y ≤ aX and b ≤ 8E + 2 ≤ aY. In both branches P ≤ aT,
T ≤ aM and T + P ≤ (1 + a)M. For the last inequality, if T ≤ M use
P ≤ aT. Otherwise the sparse price is M. Apply the first purchase bound
when R ≥ M. If R < M and a purchase occurs, the trigger gives T ≤ C + R,
so the second bound is at most (1 + a)(C + R). Without a purchase use
R < T ≤ aM. Layouts with no savings never buy. Summing over layouts
preserves the bound. Hybrid has this same routing guarantee against hindsight
on the projected change sets. The implementation recomputes that comparator
independently and checks both inequalities using integer squares.

These arguments use familiar incremental view maintenance, sparse posting
lists, projection and ski rental. A unit counts a listed operation. Dictionary
collisions, allocation sizes, diagnostics, policy arithmetic and integer bit
costs are outside this accounting. For example, posting order can accumulate
many small terms before cancelling a 401-bit product that cancels immediately
in scan order. The ordered replies remain exact. Floating-point sums and
observable callback order would require a different contract. No elapsed
speedup follows from the counts alone.
