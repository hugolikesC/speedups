# Checking ordered palette remaps

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
the reviewed modules. The audit checks each evaluator independently
against a scalar simulation. A mismatch raises an exception.

## Model

An editor applies color remaps in order. Each effect selects a new tool
bank and a seven-color lookup table from the incoming bank. Local swatch
numbering starts at the effect's absolute position modulo seven. Repeating
an effect keeps that position fixed. The answer contains the final bank
and the image of all seven original swatches in order.

The scanner transforms the entire palette. Joining two results applies
the right map to the output of the left. The oracle instead follows one
swatch at a time through a rotated list of labels. Inputs and contributions
are opaque, immutable and unhashable. Their comparison operators raise.
The checks inspect the exact reply types and payloads and recheck every
saved answer after dropping the evaluators.

## Structural challenges

* A synthetic editing session mixes partial previews, repeated effects,
  changes to the same position within a batch and cache clears.
* Two solid fills at positions 7 and 10 initially select the same color.
  Editing position 7 can leave the same set of representative positions
  at its block while changing which one must survive the next block.
  The later fill must still win. A subsequent rotation after a fill gives
  a map different from either operand. This tests fallback during repair,
  a clipped final block and every interval of a 32-effect sequence.
* Several initial banks reach a three-bank cycle by different routes.
  Each lap acts as a four-cycle with a three-step transient, possibly
  conjugated by a reflection and the slot rotation. Squaring the lap
  changes the map, while the fourth and eighth powers agree. The test
  checks residues, short walks, replacement of one of two equal effects
  and counts up to 2⁶³−1.

For the long-count fixture the oracle directly checks that 12 and 24
visits agree for every bank and swatch at both tested positions. Since
each visit is deterministic, all counts from 12 onward can then be
reduced modulo 12 relative to that point. This shortcut applies only
to this fixture.

The run checked 1,008 operations per evaluator, comprising 664 queries,
307 repetitions, 30 edit batches and 7 clears. All 1,942 saved replies
across both evaluators matched. The test covers small finite maps. It
does not exhaust arbitrary associative joins or exercise the transition
graph's memory limit. A surviving edited representative can still force
repair through the entire remaining suffix.
