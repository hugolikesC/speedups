# Reusing parts of a parameterized decision path

The comparison recorder is broadly applicable when larger parameters can
only turn failed threshold tests into successes along the same path. Its
weakest case is a sweep with many distinct paths. A single changed decision
can invalidate a whole answer even when most later decisions still apply.
The submitted index fallback limits that exposure.

The competitor sorts distinct limits and caches **local decisions**.
For every reached origin, it stores the next line end or retained point
and the first limit that invalidates that edge. A line always consumes
at least one box. On a trail, every earlier rejected point remains inside
the larger radius, so a refreshed search starts just past the old destination.
This holds even on a looping trail. The minimum expiration along a path
also certifies reuse of the whole answer.

Queue service at least as large as the maximum queried capacity resets
every possible load. The competitor splits there and replays only expired
groups. Each group's first possible change is the minimum rejected load
including its proposed arrival. Rejections concatenate in index order.
The last group supplies the final load.

| Job | Distinct answers, seeds 1 / 2 | Local work before reuse | Local work after reuse |
|---|---:|---:|---:|
| Layout | 4 / 4 | 60 / 62 | 55 / 60 |
| Trail | 13 / 9 | 217 / 131 | 118 / 91 |
| Queue | 9 / 6 | 864 / 576 | 464 / 416 |
| Spread layout | 82 / 80 | 3337 / 3079 | 418 / 394 |

Counts compare rebuilding each distinct answer with refreshing only changed
parts. Units are edge resolutions for layouts and trails, event evaluations
for queues. The checker derives these from the output paths. They exclude
sorting, index construction, cached lookups, point scans per edge and output
assembly. The spread layout still visits every listed edge. These counts
do not establish a runtime ranking.

This transfers to computations with reusable local state or reliable resets.
Without resets the queue may replay every event. Setup and lookups can cost
more than a plain scan when few limits are requested. Run
`python3 -B check.py /path/to/trial.py` for exact ordered comparisons.
