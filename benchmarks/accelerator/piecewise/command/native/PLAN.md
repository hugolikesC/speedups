# Native controls for Curve

Run the exact same file through the released Go program and an application-specific Go function. Use two sets of seeds for the original 24 generators and lengths 8 and 200,000. The earlier seeds are 430371 plus roster position and the additional seeds are 1278901 plus position. The files use compact JSON for all methods. Treat these as repeated applications with different inputs. They cannot establish transfer to unseen applications.

## Fixed plan

- Compare 96 jobs. Check the 24 formulas on 1,000 additional instances each before timing. Require an exact answer, exit code zero and no standard error from every timed calculation.
- Use Curve 1.0.0 unchanged. Compare the specialist program built once with all 24 formulas and an explicit application name. The specialist has the advantage of knowing the data shape and skips validation of unrelated fields. Measure a second Curve invocation with one Go scheduler processor to test a possible startup saving. Each program sees an explicit environment, with only this one setting varying.
- Include a diagnostic that uses the same specialist binary to read and decode the file and print the length. It omits the calculation. Its sole purpose is to show how much launch and input handling might explain. It cannot count as a correct answer to the original problem.
- Run five shuffled blocks per job in one pass, then reverse both job and method orders in a second pass. Include launch, reading, conversion, calculation, output capture and exit. Verify immediately after each measurement. Exclude building, generating inputs and verification. The binaries have already run. System file caches may be warm.
- Compare the sums of medians. Report individual wins and losses. Treat a method as materially faster only if the factor reaches 1.10 in both passes, with no more than a 10% aggregate slowdown for either length. Report differences under that threshold without recommending a change of default. No calibration, cross-job answer reuse or background processes are involved.

A separate first-execution study is needed to investigate newly created executables. This comparison concerns new processes using existing binaries.
