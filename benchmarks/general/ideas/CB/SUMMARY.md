# Skipping repeated state transitions while preserving every output byte

A queue holds 31 items. At capacity, each tick with three net arrivals leaves the depth unchanged and adds three to the loss count. The queue emits a single event when it fills. It can account for many such ticks by multiplying the loss per tick by their count. In the queue test, processing three records took 64 step calls. The direct loop made 7,168.

## What makes a jump exact

Each input record gives an action and a repetition count. A deterministic step with no side effects takes the current state and the action, then returns a new immutable state, a signed integer increment and a byte string. The caller sees only the final state, the sum of increments and the concatenated bytes in order. Neither the sum nor the output may influence a later step. Every other influence must be part of the state or the action.

Suppose the same state occurs after steps 10 and 16 of a run. With the action unchanged, the next six steps must follow the same path and return to that state. The difference between the two running totals gives the increment per cycle. The bytes appended since step 10 give its output, even if some steps were silent. For the remaining whole cycles, multiply the increment by the cycle count, add it to the total and append that many copies of the bytes. Execute any leftover steps normally.

## Paying for discovery

The implementation in `experiment.py` executes runs shorter than 64 steps directly. Otherwise it keeps one checkpoint containing the state, running total and output length. It starts at step zero and compares each new state with the saved one. After steps 1, 3, 7, 15 and so on, a mismatch replaces the checkpoint, doubling the search window. The initial budget is one ninth of the run, rounded down. A miss leaves all completed work intact. Each search starts fresh.

If the budget cuts a window short, the algorithm can step to its end and compare once there, provided eight more copies of that window would fit. Including this extra comparison, the search uses at most one state comparison per eight actions in the run. An accepted jump requires fewer than 30 percent of the direct transition calls.

## A row of 4,096 pixels

In one test, a rasterizer adds 85 to an error accumulator at each pixel, emits a dot on overflow and keeps the remainder modulo 256. The state repeats every 256 pixels. The checkpoint at pixel 255 first matches at 511, beyond the usual cutoff of 455. Without the endpoint check, the rasterizer made all 4,096 calls.

With that check, it executed 512 of the direct loop's 4,096 calls. It made 456 state comparisons and saved nine checkpoints in succession. Fourteen writes replayed 3,584 bytes from a 256-byte buffer. Both versions returned all 4,096 pixels, the same error and the same dot count. These counts depend on the input. Both methods copy the entire output into the final result.

## Where the work remains

The replay buffer holds at most 4,096 bytes and at most one eighth of the repeated output. The algorithm declines replay if it cannot skip at least four calls per write. Only two 1,536-byte frames fit, so the frame test still took all 513 calls. Expensive comparisons, short runs and a long wait for the first cycle can also consume the potential savings. Discovering runs in raw input requires a separate scan.

Equal output alone proves little. A deadline test emitted nothing for 4,999 ticks before raising an alarm. The clock had to remain in state. The search added 1,001 comparisons and still made all 9,000 calls.

## Applying the idea elsewhere

The variant in `trial.py` keeps a bounded history of states so it can recover a partial cycle too. A tank controller logs changes in pump speed and sums squared speeds. A halftone printer carries two previous pixel errors. A weighted dispatcher records worker choices and counts switches. The adverse dispatch case uses weights chosen to keep credits from repeating within a run.
