# Checking nested queries after edits

Start with two inputs equal to 5 and a switch set to zero. Question 0 returns
the second input. Question 1 uses `read(0)` while the switch is off and `ask(0)`
when it is on. Question 2 returns ten times question 1 plus one.

Turning the switch on leaves the answer 51 and the dependency number 0
unchanged. But the dependency now names a question. Changing only the second
input to 7 must make the answer 71. This is one of the small traces in
`audit.py` that expose stale dependencies even after an unchanged answer.

## Run

Use Python 3.10 or later and the standard library. Run the standalone self-test
from this directory. The second form also catches accidental comparisons of
bytes with text.

```sh
python3 -B check.py
python3 -B -bb check.py
```

Pass a factory to `exercise`. The included reference is a working example.

```python
from audit import exercise, reference

print(exercise(reference))  # 1284
# With your own factory in scope, call exercise(make).
```

`make(initial, count, compute)` starts a new engine. Each `apply(edits, requests)`
updates all input slots in the edits dict before returning a plain tuple of
answers in request order. Even an empty request commits edits. The callback
`compute(q, read, ask)` may read inputs and ask lower-numbered questions on
paths determined by current answers.

The reference discards its memo on every call. The audit checks exact types
before equality, keeps old replies and checks that the engine leaves caller
edits intact. An `AssertionError` identifies the stream, zero-based frame and
answer position when applicable. Construction and application errors preserve
their original cause.

## Coverage

The suite uses 17 engine instances for 1,284 frames and 2,308 requested answers.

* Four engines overlap. Three share one unhashable callable and a fourth uses
  a different computation with the same inputs and question count. The caller
  clears and reuses a dict between calls. Other cases include zero questions,
  no inputs, repeated requests, valid `None` values, signed limits and changes
  between bytes and text inside a computation.
* A wide join asks 257 children. A later frame requests 200 answers in a
  permuted order with repeats. Another trace activates one block of 23 links
  at a time, starting at the highest block. Every live path fits in 24 calls.
  Following obsolete edges first could instead walk through 1,104 links
  across 48 historical blocks.
* Two seeded random programs each run for 73 frames. Answers select both
  child questions and input positions. The last frame requests every question
  in reverse order.

The exhaustive portion uses three bits, one a switch. Each bit can be omitted,
written as zero or written as one. The eight possible states each have 27
outgoing actions. A transition changing `d` bits has `2^(3-d)` possible labels
in either direction, so a connected, balanced graph admits an Euler circuit.
All 216 labelled transitions run under each of three schedules. The parent
is requested immediately, after a silent edit, or twice around another
question with reversed edit order. Each circuit switches the gate 72 times,
36 of them with an unchanged selected value. A later edit must survive 127
more calls with no requests.

## Verification and limits

`check.py` compares direct recursion against a full calculation in question
order on the synthetic fixtures. It checks literal answers, transition
coverage, depth and 20 deliberately faulty implementations. Direct recursion
uses 14,154 callback calls across 7,173 distinct engine, frame and question
combinations. The audit imposes no call-count target on a supplied engine.

`audit.release_probe(make)` separately reports whether a weak reference to
a test callback clears immediately after dropping the engine and callback.
Collection can be delayed, and the callback can have a different lifetime
from its engine. This observation does not determine pass or fail. The
finite checks cannot certify bounded storage, rule out cycles or detect
every transient mutation. Keep verification outside timed runs.
