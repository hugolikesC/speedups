# How many steps can one call avoid?

Can one piece of Python predict long stretches of several different simulations, verify that prediction from the program and still save time after paying for a fresh interpreter? The existing [periodic solver](../../../docs/periodic.md) takes a supplied schedule of linear updates. This experiment accepts the code for a single integer step. It must discover useful structure in the current call.

## The candidate

Given a small tuple of integers, a function and a step count, execute a short prefix. Look for a polynomial trajectory at the end of each block of steps. Evaluate a whole block on polynomials in the block number. Require an exact polynomial identity for the next block, with all the guards on that path proved for a consecutive interval of block numbers. A constant or repeating state is a special case. Stop at the first unproved block. An observation alone never justifies a skip.

Use a portable source file and no installed accelerator, prior run, answer cache, background process or training data. Prefer the original loop at small sizes. If a program cannot be recognised, or an attempted proof fails to pay for itself, finish directly. The function is trusted and the ordinary control calls it once per step. Compare final states by value.

## Independent programs

Three AI contributors have been asked for eight programs each in parallel with the engine work. They receive the same interface and a different range of subject areas. No requirement for a particular recurrence, number of phases or successful shortcut was given. Freeze the engine and timing protocol **before reading the implementations**. Retain every submitted case. Check any failed independent solution against the literal step and disclose corrections separately. A second design after inspection would be a development result.

Each file defines `initial(seed)`, `step(x, y, ...)` and `control(state, ticks)`. A state is a tuple of two to twelve ordinary integers. The step uses local assignments, conditions, integer arithmetic, comparisons, positive divisors and a tuple return. The control is an independent implementation. Contributors can choose a tighter loop, a special formula or a different algorithm.

| Panel | Subject areas |
| --- | --- |
| A | Motion, sensors, instruments and physical processes |
| B | Inventory, staffing, queues, budgets and schedules |
| C | Media, games, interfaces, geometry, calendars and sports |

These are controlled synthetic examples with a shared interface. The sample is deliberately small and does not estimate coverage of arbitrary Python code. The contributors may have previous experience with this repository.

## Timing rules

For each of the 24 programs, take 8, 4,096 and 1,000,000 steps. Use seeds 48,321,701 and 93,759,307 plus the zero-based index within the 24 ordered files. Take two passes on CPython 3.13 and 3.15 on one Apple Silicon Mac. Shuffle cases within each boundary. Use three shuffled blocks of all methods per case. Reverse the case order and the full method sequence on the second pass. Report per-case medians in nanoseconds before rounding.

1. **Ordinary.** In a Python function, set `state = step(*state)` once per tick.
2. **Specialist.** Invoke the independent function on the same starting tuple and count.
3. **Candidate.** Invoke the shared engine on that tuple, count and step. Include every check, discovery, proof and ordinary fallback.

For the first answer with modules already loaded, exclude preparing inputs and checking output. Start before the candidate inspects any function or state. Do not retain an index between calls.

Also use fresh Python processes with an empty bytecode directory and, separately, one populated on other inputs. Include startup, reading arguments, importing the application and any engine it needs, generating the starting state, computing, writing the answer and exiting. Route ordinary and specialist jobs around the engine import. Do not install anything or allow timed bytecode writes. Filesystem pages can be warm. Observations in different launches use distinct processes. These conditions do not measure the time to acquire Python or download the files.

Check every answer against the literal loop, including an exact tuple of plain integers. Keep all failed matches and slower examples. Log the candidate's step accounting separately from the timer. Stop if an answer is wrong, archive the failure and require a new frozen version before repeating.

## Decision

At each size and boundary divide sums of per-case medians for the control by sums for the candidate, one ratio per pass. Show the range and counts of wins, as well as the worst loss. Compare with both baselines and with the faster control chosen per case. A ratio above 1.10 on all four passes counts as a gain. Report the number of individual programs exceeding 10× on **all four passes** from launch with empty bytecode. A large isolated ratio alone does not establish a general improvement.

The primary comparison is at one million steps, from launch with empty bytecode. A broad tenfold result would need an aggregate ratio above 10 against the faster control in every pass and at least 13 of 24 programs above 10 in every pass. Whether or not that succeeds, keep the complete tables. A result here cannot prove a speedup for every program.
