# Reuse summaries when a caller only has complete file versions

[SnapshotReducer](../../../docs/revisions.md) accepts a fresh immutable byte string on every update. It tries to locate reusable pieces and maintain an ordered summary. The [measurement plan](PLAN.md) separates familiar examples from four new applications. The [full results](RESULTS.md) include setup, first replies, total time, byte counts and losses. A [second experiment](../../general/histories/README.md) uses actual source revisions.

The four new applications cover different failure modes.

| Input | What changes |
|---|---|
| [Line endings](wholesale/README.md) | Most of the bytes change and the direct operation is cheap. |
| [Pen strokes](moving/README.md) | The same middle section can appear at a different offset. |
| [Dry spells](ordered/README.md) | Combining two summaries in the wrong order changes the answer. |
| [Loom audit](probes/README.md) | Small sampled regions can suggest more reuse than actually exists. |

## Reproduce the measurements

Run from this directory in a trusted source checkout on regular CPython. The [manifest](sources.json) fixes the compared files. Keep the two published records intact.

~~~sh
export PYTHONHASHSEED=280173
python3 -I -B -S -bb check.py
python3.13 -B -S benchmark.py --replay py313.json
python3.15 -B -S benchmark.py --replay py315.json
python3.13 -B -S tables.py
~~~

Replay checks answers, inputs, work counts, run order and record structure. Only an independent run can test the observed elapsed times. Use a new path for each record.

~~~sh
python3.13 -B -S benchmark.py --measure --out local-313.json
python3.13 -B -S benchmark.py --verify local-313.json
~~~

Running on a busy host, changing the interpreter build or changing the balance of cheap and expensive operations can change which method wins. For deployment, measure complete streams from the intended application.
