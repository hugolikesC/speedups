# Resolve the settings before caching a preview

The strongest challenge to a learned read tree is a renderer whose arguments
are already easy to resolve. Cache by width and indent, crew size and extra
start, or levels, offset and feedback. These two or three integers, with
`None` for no extra worker, determine the complete preview. Selecting a
different pool with the same staffing can reuse the answer. An extra worker
available at time zero is equivalent to one more regular worker.

The competitor processes every edit in order and returns every preview and
the final settings. All caches start cold. The following render counts come
from enumerating distinct read paths with the submitted twelve-miss fallback
and distinct resolved argument tuples. Each cell shows seed 1 / seed 2.

| Job | Edits per seed | Read tree | Resolved arguments |
|---|---:|---:|---:|
| Page settings | 192 | 30 / 28 | 30 / 28 |
| Worker pools | 192 | 18 / 17 | 16 / 15 |
| Gray strip | 192 | 45 / 40 | 45 / 40 |
| Width sweep | 96 | 96 / 96 | 96 / 96 |

The sweep defeats both caches. The competitor also changes the cost of a
miss. It indexes cumulative word lengths once and binary-searches each
line end. For gray levels it builds a 256-byte curve per interval count
and uses byte translation when feedback is off. Dispatch retains a heap
ordered by availability and worker ID. Any runtime comparison therefore
includes renderer differences. Render counts alone cannot establish speed.

Explicit keys fit small stable interfaces. They require maintenance whenever
a renderer gains another input. The tree can discover those dependencies
automatically and skip inactive edits without resolving the keys again.
The competitor pays a lookup on every edit and retains every distinct
answer until return, including when widths never recur.

Run `python3 -B check.py /path/to/trial.py` for full ordered comparisons.
