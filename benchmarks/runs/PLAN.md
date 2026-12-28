# Development plan for repeated state transitions

The specification contains two state-by-symbol tables. A request starts
at its own given state with score zero and processes ordered pairs
`(symbol, count)`. Each step adds the score in the current state before
moving to the next state. Return the final state and the exact signed
total. An empty request body returns the starting state and zero.
For example, a two-state toggle with scores 4 and −1 starting at state
0 ends at state 1 with total 7 after three steps.

## Public development profiles

| Profile | States | Symbols | Requests | Structure |
|---|---:|---:|---:|---|
| quick-turns | 96 | 16 | 88 | Single-cycle rotations, 44–64 runs generally shorter than their cycles |
| two-phase | 2 | 1 | 80 | A toggle, with one to three adjacent records of 1,500–3,200 steps each |
| settling-levels | 64 | 4 | 80 | Bounded moves toward distinct targets followed by stationary scoring |
| mixed-gaps | 49 | 12 | 80 | Mostly small counts and one long pause among random transitions |
| long-transients | 93 | 13 | 64 | Each symbol has a chain leading to a cycle and signed scores spanning a wide range |
| routine-panel | 24 | 6 | 90 | Five recurring sequences of commands, scattered length and symbol changes |

Each profile includes an empty run list, a zero count and distinct
initial states. Total represented steps are between 100,000 and
1,000,000 per stream. The seeded generator stores only tables and run
records. Run `python3 -I -B -S -bb check.py` from this directory.
It validates the streams and compares direct steps to independently
composed powers of each transition. A separate two-state check covers
the largest legal count, 2⁶³−1, without expanding it. The two printed
digests cover the generated data and reference answers.

## Methods

The five candidates are BH, BI, BJ, BK and BL. Whole directly steps
ordinary counts and has a fallback for enormous inputs. Basic detects
and skips cycles separately within each run. The eighth entry, Control,
repeats Whole in development and uses the application's own specialist
in transfer.

## Selection and prospective transfer

Freeze these profiles before choosing a candidate. Development uses
seeds 346121 and 680213, giving 12 streams. The transfer panel consists
of eleven independently authored applications on seeds 796553 and
503111, giving 22 streams. Each engine receives only its specification
at construction, followed by one request at a time.

Run on one arm64 Mac using GIL-enabled CPython 3.13 and 3.15. For each
stream and interpreter, use one warmup and eight measured rounds with
the eight entries balanced across positions. The complete measurement
includes construction, all requests in order and engine release. Keep
the replies alive through the end of the measurement. Record the time
through the first reply separately. Verify the exact ordered outputs.

Use only the 3.13 development results for selection. For each stream
sort the eight complete durations in integer nanoseconds and add the
fourth and fifth, exactly twice the median. Multiply these twelve sums
for each eligible candidate using integer arithmetic. Choose the lowest
product among the five correct candidates and break exact ties by
alphabetical label. This is equivalent to minimizing the geometric mean
of complete medians while avoiding rounding. Publish the choice before
opening any transfer generator. Carry it unchanged into both interpreters.

Report the geometric mean of the paired Whole-to-method complete median
ratios, sums of medians, and per-stream wins, losses and ties. Report
the other controls too. Keep the development and transfer panels and
the two interpreters separate. The profiles sample selected types of
work on one machine. They establish neither population frequencies nor
a guarantee for future inputs.
