# Pushing changes through conditional queries

Use `candidate.make(initial, count, compute)` to create an independent engine. Each `apply(edits, requests)` updates the inputs together and returns a tuple in request order, including duplicates. A call with no requests still installs its edits.

```python
from candidate import make

def compute(q, read, ask):
    if q == 0:
        return 2 * read(0)
    if q == 1:
        return read(1) + 1
    return ask(read(2))

engine = make((2, 7, 0), 3, compute)
assert engine.apply({}, (2,)) == (4,)
assert engine.apply({0: 6}, ()) == ()
assert engine.apply({2: 1}, (2, 0, 2)) == (8, 12, 8)
assert engine.apply({2: 0}, (2,)) == (12,)
```

Use Python 3.10+ and run `python3 -B -bb check.py` in this directory. The checks compare against a fresh evaluator, verify that callbacks are live and unique, exercise changes of branch and evaluation order, and check reverse links, cache transitions and object lifetime.

## How work stops

The engine learns a question's direct dependencies in first-use order. It keeps reverse links from inputs and child questions to their users. An edit marks direct readers for execution. A growing list pushes a weaker “check children” flag to their ancestors. A byte per question keeps the worklist free of duplicates. Empty requests defer propagation and coalesce changed input indices.

When asked for a flagged ancestor, the engine checks old children in order. If their answers stay equal, it reuses the ancestor. At the first changed answer, it runs the ancestor immediately so an obsolete conditional branch stays dormant. A changed direct input also forces a run. Every run replaces the trace, even when only its order changes or a different branch gives an equal result. Equality requires matching types.

There is a second stopping point. Before observing any data, a fixed question always makes the same first access. Following initial `ask` calls leads to a question guaranteed to be live whenever that root is requested. After seeing equal answers, the engine tries refreshing such readers **before** spreading flags. It takes the lowest newly affected reader first. Smaller clean questions are still valid because any lower affected reader either already returned an equal answer or was already marked along with its users. An uncertified reader ends this pass. A changed answer queues newly affected parents and ends the pass too. This can spare an entire fan-out even the cost of marking.

The `work_counts` test uses eight independent chains, each six questions deep. Over ten calls every input increases by two between calls. Each leaf returns parity, so all answers stay equal. A fresh memo executes 480 callbacks. This engine executes 48 on the first call and eight on each later call, for 120 total. This counts avoided work. Elapsed time also depends on callback cost and graph maintenance.

## Costs and limits

With I inputs, Q possible questions and E retained direct edges, setup takes O(I + Q) and persistent storage takes O(I + Q + E) references and flags, plus scalar payloads. Clean lookups cost O(1) each. Other costs include scanning edits, visiting newly affected links, checking traces, callback work and scalar comparisons. The optional early pass builds a set from the requests and sorts D newly affected readers in O(D log D) time only when D fits within the request count.

Heavy repeated recomputation can cost more than a fresh evaluation. When more than a third of known questions rerun in each of two successive input states, the engine favors plain memoization for 8 to 24 updates with demand. Broad edits or movement to unseen roots can also select or extend that mode. A plain memo lasts only while inputs stay unchanged. Switching modes discards old results, so these heuristics affect cost alone. Rebuilding arrays and losing useful cached work can hurt with tiny requests, rapidly shifting demand or frequent phase changes.

The callable must be pure, deterministic and nonthrowing. It may only ask lower-numbered questions, with at most 24 nested calls on a live path. It must use the supplied accessors only during the call. Inputs and answers are exact integers excluding booleans, strings, bytes or `None`. Equal values of the same type must be interchangeable. Calls on one engine are sequential.
