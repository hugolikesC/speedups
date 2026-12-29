# Repeat the same commands at normal priority

This is a sensitivity check planned after seeing the [original results](RESULTS.md). The elapsed times for the very same Go executable differed between blocks. The first session used a project wrapper that requests a lower scheduling priority with `nice(12)`. This follow-up will use the default nice value of zero and run the 3.15 controls before 3.13. No other project timings will run at the same time.

Use [the released executable](https://github.com/hugolikesC/speedups/releases/tag/speedindex-v1.0.0) after verifying it is byte-identical to the original. Use the exact original Python modules, workloads, qualifications, five arms, schedules, timers, 20 matched rounds, output comparisons and decision rule in the [original plan](PLAN.md). The two tasks, four controls and two interpreter blocks give the same 16 primary comparisons. Keep the original 800 observations intact. Collect 800 more, retaining every loss and failure under the original stop rules. Evaluate the repeat on its own. A repeat pass requires its paired median ratio to reach 1.20 and the executable to win 16 or more matched rounds **in each** of the 16 primary comparisons. Report the secondary tasks too.

This is a further session on the same host, with the same documents. It cannot independently confirm performance on another machine. The changed run order, priority and intervening host activity prevent assigning any change in elapsed time to one cause.

## Reproduce

Use the [same inputs and matching modules](README.md). For a fresh run place any previously published `repeat313.json`, `repeat315.json` and `REPEAT.md` outside a disposable working copy. Run these steps in the study directory at the default process priority.

```sh
"$P315" -IBS repeat.py run --binary "$bin" --zip "$ZIP" --modules "$M315"
"$P313" -IBS repeat.py run --binary "$bin" --zip "$ZIP" --modules "$M313"
"$P313" -IBS repeat.py render
```

To verify a complete archive offline without taking measurements, use `python3 -IBS repeat.py verify`. Replaying the original commands without clocks still exercises the same executable, inputs and expected bytes.
