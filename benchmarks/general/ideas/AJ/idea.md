# Replaying an observed loop with a budget for false matches

A raw byte stream can contain long repeated action sequences without run
lengths, edit hints or a known period. The method replaces repeated transition
calls with exact contiguous byte comparisons and bounded output copies. It
still reads the input and materializes the entire answer.

## Contract

For a bounded integer control state `q` and byte `a`, a pure, total
`step(q, a)` returns `(next_q, signed_integer_delta, emitted_bytes)`. The
full state is the control and a running exact integer total, initially zero.
The result is the final control, total and concatenated output in order.
Only the control and action can affect the next transition. All input is
one immutable `bytes` object. The output must fit in memory.

For example, next-fit packing keeps the current load in control. Each sealed
bin contributes unused capacity to the total and emits its load. Replaying a
loop restores the same load, increases waste and appends the sealed loads
in order. The other examples parse delimited text with quote toggles and
convert grayscale pixels to black or white using carried quantization error.

## Discovery and proof

1. Every 16 scalar actions, associate the current input position, control,
   total and output length with one of 256 slots selected by control and the
   next byte. Overwrite on collision. Each four scalar actions earn one byte
   of trial allowance, capped at 2,048. Inputs shorter than 80 go direct.
2. Suppose a previous checkpoint is p actions back with exactly the current
   control. Require p bytes available and p within the allowance. Clear the
   allowance on **every** trial. Compare all p bytes by exact prefix equality
   against a view of the previous interval. A miss executes the next stride
   normally. The slot alone can never certify a match.
3. A hit proves a loop. Determinism gives the same control path, additive
   change and ordered emission for the next copy. Extend by at most the
   number of copies already proved, capped at 2,048 bytes per test. The
   compared source is therefore already known periodic. On the first miss,
   bisect the failed span to find the last complete matching copy.
4. For k extra copies add k times the difference from the saved total and
   replay the exact suffix after the saved output offset k times. Advance
   by kp with control unchanged. This preserves the complete prefix result
   by induction, including checkpoints spanning earlier jumps. Process a
   partial copy normally. No prediction survives as an unverified answer.

## Costs and switching

Let D be actual scalar calls, J jumped actions, N = D + J and B final output
bytes. The direct loop makes N calls and N output extends. Both paths append
B logical bytes and freeze B bytes into the result. The guarded path pays for

- One 256-slot initialization and one input view for N at least 80. Each
  scalar batch takes a view of at most 16 bytes. At most floor(N/16) probes
  each read one lead byte and replace one four-integer record. Occupied
  probes compare control and check eligibility. No history grows with N.
- Trial widths totaling at most D/4, since trials consume disjoint deposits.
  An unrelated phase can inherit at most 2,048 credits. Every comparison
  uses a view, with no copied input payload. Reported widths are requested
  prefix lengths, an upper bound on logical positions compared. Early exit
  and physical memory traffic depend on the implementation.
- Extension widths totaling at most 3J. Before the first failure with k
  copies confirmed, successful extensions cost (k−1)p. The failed test
  spans gp with g at most k. Bisection costs at most (g−1)p because each
  test shrinks the gap by at least its tested length. Thus a switch costs
  less than 4,096 bytes of failed extension and refinement per jump. A false
  initial trial costs at most 2,048. No speculative callbacks are executed.
- One subtraction, multiplication and addition of totals per jump. Integer
  costs depend on bit lengths. For a period emitting m positive bytes,
  form a group of h = min(k, floor(2048/p)) copies. Scratch copies cost
  m bytes plus hm when h > 1. Both buffers can briefly coexist. Replay
  makes ceil(k/h) extends, using a view for a short last group. Silent loops
  need none. Scratch traffic is at most twice replay output, with peak at
  most 3,072 times the maximum per-action emission size. Counts exclude
  allocator growth, callback internals and interpreter overhead.

A sufficient opportunity is a sampled loop of period p at most 2,048 with
an undisturbed slot and no competing trials. Starting with zero credit,
four passes fund the fifth. No such opportunity is guaranteed. The method
breaks even only when avoided callback, accumulation and per-action append
work outweighs probes, view creation, comparison, jump arithmetic, scratch
copying and replay writes. Dense output remains linear. A cheap specialized
whole-buffer routine may be preferable. These are operation bounds, not
a wall-clock guarantee.

## Differential evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with Python 3.10+. Both compare full results. The demo also reports scalar
batches, occupied slots, candidates, initial and extension test counts,
replay bytes and replay writes. Each row below has 32,768 direct calls.
Switch rows alternate two repeated and two unrelated regions at unaligned
boundaries, without resetting control.

| Input | Calls | Probes | Jumps | Trial bytes | Extension bytes | Output bytes | Scratch bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fields | 64 | 5 | 1 | 16 | 32,688 | 2,048 | 129 |
| Fields switch | 16,544 | 1,036 | 2 | 2,032 | 20,416 | 1,056 | 258 |
| Packing | 3,760 | 236 | 1 | 784 | 28,224 | 3,343 | 240 |
| Packing switch | 22,576 | 1,413 | 2 | 2,272 | 12,544 | 6,996 | 480 |
| Halftone | 224 | 15 | 1 | 48 | 32,496 | 32,768 | 2,064 |
| Halftone switch | 16,736 | 1,048 | 2 | 96 | 22,032 | 32,768 | 4,128 |
| Unrelated | 32,768 | 2,048 | 0 | 3,872 | 0 | 10,598 | 0 |
| Long cycle | 32,768 | 2,048 | 0 | 0 | 0 | 32,768 | 0 |
| Decoy | 32,768 | 2,048 | 0 | 6,144 | 0 | 0 | 0 |

The decoy changes the last byte of each 2,048-byte window while preserving
every candidate's lead byte. Removing the allowance admits 1,793 failed
trials requesting 3,672,064 bytes instead of three requesting 6,144.
Conversely, removing it on regular packing needs only 1,408 callbacks.
The allowance can delay genuine reuse. A uniform grayscale value of one
has a 255-step error cycle, which recurs at stride boundaries only every
4,080 steps. It defeats the window. Repeated 31-byte bursts also defeat
the slot selection, leaving all 31,744 calls and 7,664 trial bytes.

A hidden dependence on the total breaks correctness. For example, if a
constant action emits a marker every hundredth step, replaying the first
silent 16-step loop could omit the marker. Include the phase modulo 100
in control. External side effects, hidden state and nonassociative floating
point accumulation are outside this contract.

## Related ideas

The ingredients are familiar from finite-state transducers with output,
cycle skipping in simulation, LZ77-style backward matches, exponential
search and amortized analysis. The experiment combines exact observed
state recurrence with a scalar-work allowance and a bounded search when
a repetition ends. No novelty or universal acceleration is claimed.
