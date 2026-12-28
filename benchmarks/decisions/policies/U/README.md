# Reusing comparison decisions with protected re-admission

Wrap an existing decision procedure with `fn = policy.make(solve)` and call
`fn(x)` in request order. Each wrapper owns one cache. For example, a
dispatcher packs orders in sequence until the next order would exceed a
load limit. When order volumes are multiples of 1,000, many nearby limits
give the same complete packing plan. The procedure can use both
`x < minimum` and `used + volume > x` without annotating the plan.

## Why a hit is valid

The input is a plain integer from 0 through 2⁶³ − 1. The deterministic
solver must depend on it only through the six rich comparisons against
plain integers. Either operand order works. The solver must use fixed data,
have no side effects, and return an immutable answer independent of the
setting except through those decisions. Arithmetic on the setting, using
its truth value, returning it or testing its type would break this argument.

On a miss the solver receives a proxy holding the requested integer. Its
inclusive bounds start at the whole domain. For example, a true `x < k`
caps the upper end at k − 1. A false result raises the lower end to at
least k. The other inequalities use the same rule with the appropriate
strictness. Reflected comparisons reach the reversed proxy operator.
Equality pins the interval to one point when equal. A comparison finding
unequal values excludes the tested point and retains the side containing
the request. This can leave a second valid region undiscovered. Limits
outside the domain never enlarge the interval. With no comparisons the
whole domain remains valid.

Every setting retained after a comparison gives that same Boolean. By
induction the solver reaches the same next test with the same bound, even
when the bound depends on earlier decisions. The full reply follows.
The resulting interval is the maximal connected component containing the
request for that exact trace. Two components sharing a point would have
the same trace at that point and therefore the same component. This makes
the intervals disjoint and their lower endpoints sufficient identifiers.

## Keeping frequently reused answers

Check the last interval first, then find the predecessor in sorted lower
endpoints and check its upper bound. A hit marks one reference bit. All
new answers enter a FIFO queue. A second queue protects up to 112 of the
128 resident answers. Both queues share entries with the sorted index.

At capacity, move referenced arrivals at the front into available protected
slots. An unreferenced arrival can be evicted immediately. When a referenced
arrival competes with a full protected queue, the oldest protected entry
gets one second chance if its bit is set. It moves to the back with its
bit cleared and the challenger loses. Otherwise the challenger replaces it.
One-use scans therefore leave protected entries alone.

Remember up to 128 evicted lower endpoints in eviction order. A returning
component still needs a fresh solve. Its lower endpoint earns a reference
bit on admission, so a cycle longer than the resident cache can earn
protection without first scoring a cache hit. These records contain no
replies. Neither queue tests, compares or hashes answers.

Construction creates empty containers. For capacity C, the last-interval
test takes constant work and the other lookup takes O(log C) integer
comparisons. A miss adds a solve, proxy work for each executed comparison,
and up to O(C) queue work and index shifts. Endpoint dictionary operations
assume ordinary hashing costs. The wrapper retains at most C replies between
calls and O(C) small records. Releasing it drops those references. Large
reply objects and the solver's own data can dominate memory.

## Direct checks

Run `python3 -B check.py` from this directory. The script checks typed
answers against direct calls, including saved answers, two simultaneous
wrappers, both operand orders, very large bounds, nested decision trees
and opaque replies. The counts below cover fresh wrappers.

| Stream | Distinct settings | Direct solves | Wrapped solves |
| --- | ---: | ---: | ---: |
| Packing 128 orders | 1200 | 1200 | 56 |
| Unique singleton lookups | 768 | 768 | 768 |
| Six passes over 160 bands | 960 | 960 | 512 |
| Hot bands around a one-use scan | 640 | 640 | 480 |
| Switching sets of 128 bands | 1536 | 2304 | 704 |
| Repeated nested decisions | 8 | 256 | 7 |

On the 160-band cycle, a 128-entry least recently used interval cache
would miss every time because 159 other bands intervene. Conversely, on
the switching stream it would need only 384 solves, one per band in each
of three phases. Protected old entries delay adaptation. A long enough gap
can also remove the re-admission record. Cheap procedures with many unique
traces pay for inference and maintenance with little reuse. These are
solver evaluation counts only. They exclude wrapper costs and establish
no elapsed-time result.
