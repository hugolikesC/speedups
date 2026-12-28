# Choose an implementation on your own jobs

The same transformation can favor a short loop on a few records and a compiled table on a large block. Use `engine.tune` when you have equivalent implementations, representative examples and enough future work to repay calibration. It accepts a working reference, a dictionary of named alternatives and a finite iterable of sample jobs. Each function takes one job and returns the entire answer.

~~~python
from speedups.accelerator import Accelerator

engine = Accelerator()

def adjust(code):
    return (code * 3 + 17) % 256

def original(block):
    return bytes(map(adjust, block))

def accelerated(block):
    return engine.map(adjust).bytes()(block)

plan = engine.tune(
    original, {"table": accelerated},
    (b"abcd", b"short", bytes(range(256)) * 32, b"abcd" * 4096),
    group=lambda block: len(block) >= 1024,
)

assert plan(b"next") == original(b"next")
assert plan.apply(b"abcd" * 4096) == original(b"abcd" * 4096)
print(plan.decisions)
print(plan.elapsed_ns)
~~~

Here each job constructs its own table. If your application uses a permanent, immutable table, give the tuner a function that uses that table and account for its initial cost separately. For stateful applications, start each job with its own clean state and include the entire stream in the answer. A watched calculation cannot share state with an unrelated call. A reusable plan can call any operation in the [accelerator](accelerator.md), a standard library function or your own code.

## Choosing a method

Each sample runs once through the reference and every alternative as a warm-up. The full outputs must match under the accelerator's typed immutable value rules. A candidate may return `NotImplemented` to decline a sample. This excludes that candidate from the sample's group. An exception or a wrong answer stops calibration.

Each available function runs at least four more times per sample by default. A balanced schedule gives each method the same number of turns in each position and equal opportunities to follow every other method. Two active methods use four rounds, three use six and four use four. The default can require more rounds when there are many candidates. To set the exact number, pass a positive integer as `rounds`. A truncated schedule can favor a particular method by position. Timing uses the local elapsed nanosecond clock. Verification after each call sits outside the individual timing. All calibration work counts toward `elapsed_ns`. The `timings` tuple records the sample number, group label, method name and raw measured times. A declined method has an empty time tuple for that sample.

Within each group, take the median for each sample and sum these medians for each method. By default, an alternative must save at least 10% of the reference total and take at most 20% longer on any single example. The fastest qualifying method wins. The reference wins exact ties. Other ties follow dictionary order. Set `min_gain` and `max_loss` as whole percentages. The defaults reduce sensitivity to small differences. Noise and unrepresentative samples can still lead to a poor choice.

## Using the result

* Without `group` there is one decision. An optional pure `group(job)` returns a stable immutable label, for example a size band known before execution. Keep it cheap and small. The plan retains one representative per distinct group label, selected callables and timings. If the job itself is a label, the plan retains that job. Use a separate job to check whether a group generalizes.
* `name_for(job)` shows the preferred method. Unknown groups and live jobs declined with `NotImplemented` use the reference. An exception from an alternative propagates. No path silently substitutes a result after a failed equality check.
* The choices stay fixed until you tune again. A match on examples cannot establish correctness for all future jobs. Keep input checks in the alternative. Use `Accelerator(verify=True)` to compare every selected alternative's live output against the original as well. This repeats work and can affect the calibration of any programs built with that same engine.
* Require deterministic functions and stable inputs. Results and group labels use the [value model](accelerator.md). A call can happen many times. Avoid side effects such as sending requests or writing files.

Divide calibration time by the time saved per future job to estimate how many similar jobs would repay it. Use separately held examples and count dispatch time. There is no break-even point if the selected method costs as much or more. Calibration runs only when requested and has no background activity.
