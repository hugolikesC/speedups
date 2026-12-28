# Independent review before the redesign trial

These are checks of assumptions and complete answers. They do not use clocks. Each reviewer received a reference implementation and a redesign. Some reviews deliberately probe a wider domain than the [measurement plan](../PLAN.md) permits. The public program names are target codes. During intake we ran the reviewers against the original submission before making any corrections.

## Four early disagreements

Run `python3 -I -B -S diagnostics.py` from this directory in a trusted checkout. The driver verifies the archived source hashes, requires the expected failures and rechecks the corrected implementations. It also exercises the actual [input validator](../evaluate.py). The diagnostic run succeeded on CPython 3.10, 3.13 and 3.15. The underlying scripts preserve their failing exit status when they find a counterexample.

| Target | What happened | Disposition |
| --- | --- | --- |
| [I](I/README.md) | Four of 4,131 jobs failed. Even an empty byte string reached a call that counted a text tab in bytes. | [Original](I/submitted.py) retained. [Correction](../I/improved.py) uses a byte tab on bytes. All 4,131 now pass. |
| [CB](CB/README.md) | Fourteen of 68 signed starts failed. Depth −2 with inflow 1, speed 0 and two ticks should end at 1. Applying the floor only at the end gives 0. | [Original](CB/submitted.py) retained. [Correction](../CB/improved.py) runs one exact tick when a nonempty run starts below zero. All signed starts in the check now pass. |
| [AB](AB/README.md) | All 4,552 integer jobs passed. Five additional jobs with fractional units changed the type of a result, sometimes without changing its numerical value. | Preserve the counterexamples. The timed contract excludes floats and fractions. Do not use this implementation for fractional inventory. |
| [Y](Y/README.md) | All 4,830 integer jobs passed. Floating point durations can produce an extra frame notification. | Preserve the counterexample. Only integer durations are supported in this experiment. |

The two corrections precede the measurement freeze. They do not choose an implementation by seed or application. For I the length bound and tab expansion logic are unchanged. For CB the first nonempty tick applies exactly the reference decision, updates the event list, adds the correct energy and restores the nonnegative invariant. Empty runs still do nothing. Both corrected programs also passed their original checks. These finite checks do not prove that the full algorithms agree on every possible input.

For example, to examine the signed failure and the correction separately, run the following from this directory. The first command deliberately exits with a failure.

~~~sh
python3 -B -S -bb CB/audit.py ../../programs/CB/trial.py CB/submitted.py
python3 -B -S -bb CB/audit.py ../../programs/CB/trial.py ../CB/improved.py
~~~
