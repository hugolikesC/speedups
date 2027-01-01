# Which gains survived all four comparisons?

For each of the 96 primary jobs take the lowest ratio across both turns on both systems. Count the jobs whose minimum strictly exceeds each threshold. No pooling across jobs or operating systems. The systems share one processor. This is an exploratory cross-check of the [original results](RESULTS.md) using the [Mac](measurements) and [Debian](linux/measurements) records.

| Measurement | >1× | >1.25× | >2× | >5× | >10× | >20× | >50× | Lowest ratio | Highest minimum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Import and first answer against 0.2.0 | 88 | 79 | 61 | 0 | 0 | 0 | 0 | 0.352909× n10 p6 | 3.28834× n7 p1 |
| Import and first answer against one region | 88 | 78 | 60 | 0 | 0 | 0 | 0 | 0.355578× n10 p6 | 3.32895× n7 p1 |
| Import and first answer against literal Python | 96 | 96 | 96 | 96 | 88 | 74 | 12 | 6.22727× n11 p6 | 84.0345× n3 p1 |
| Import and first answer against better ready Python | 85 | 85 | 78 | 69 | 60 | 38 | 1 | 0.348442× n4 p2 | 50.4867× n3 p3 |
| New command against 0.2.0 command | 71 | 4 | 0 | 0 | 0 | 0 | 0 | 0.209957× n11 p2 | 1.36756× n7 p7 |
| New command against better Python process | 95 | 95 | 95 | 37 | 0 | 0 | 0 | 0.617662× n11 p2 | 7.00896× n8 p4 |
| New command against unchecked C | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0.315337× n11 p6 | 1.17785× n9 p1 |
| Full Python process against 0.2.0 | 41 | 0 | 0 | 0 | 0 | 0 | 0 | 0.785771× n10 p6 | 1.13847× n1 p2 |

## The strongest case against the better ready Python function

Only one pair exceeded fiftyfold in all four comparisons. The [N3 function](../motifs/unseen/n3.py) interprets each byte as a pressure change and duration. The [P3 fixture](panel.py) is a synthetic display refresh pattern with four short disturbances. These were crossed as part of the full panel. This is a selected example of the underlying computation on constructed bytes, not a measured sensor deployment.

| System | Turn | Faster Python (ms) | Import and answer (ms) | Ratio | Skipped updates |
| --- | ---: | ---: | ---: | ---: | ---: |
| macOS | 1 | 55.18675 | 0.99567 | 55.4269× | 999,852 |
| macOS | 2 | 52.53983 | 1.04067 | 50.4867× | 999,852 |
| Debian VM | 1 | 45.15471 | 0.25377 | 177.9328× | 999,852 |
| Debian VM | 2 | 46.92341 | 0.28922 | 162.2407× | 999,852 |

The comparison charges discovery and import. It leaves interpreter launch and input reads outside the first-answer clock. Every job still checks the supplied bytes. When charging a whole command against unchecked C, only 12 of 96 jobs won in all four comparisons.

Run `python3 -IBS -bb overlap.py verify` to check this report against the original records.
