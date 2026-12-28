# Automatic incremental finite-state scans

Supply one table of state transitions and one table of signed contributions, both indexed by current state and next byte. The [scanner](scanner/README.md) turns them into a direct walk, a summary from every possible state and a composition rule. Insertions and deletions use current byte offsets. Every answer contains the final state and the complete score. The [plan](PLAN.md) compares the new editors against a complete single-state C walk as well as the [earlier editor](../splices/H/README.md) with automatically derived summaries.

The five strategies are [A](A/README.md), [B](B/README.md), [D](D/README.md), [E](E/README.md) and [H](H/README.md). The [audit](G/README.md) passes unhashable callbacks to each general engine and compares with independent scans. The [reference validator](F/README.md) checks every answer. The [analysis](C/README.md) counts actual bytes submitted to each callback separately from the number of logical state transitions.

## Reproduce the comparison

Use a complete trusted checkout on macOS or Linux. Measurement and replay require a C11 compiler with matching development headers and regular GIL-enabled CPython, version 3.10 or later. Run from this directory. Use CPython 3.13 for the selection and new filenames for recordings. The [source list](sources.json) covers the driver, scanner, original editor, development streams and eleven privately hashed test generators.

~~~sh
python3 -I -B -S -bb scanner/check.py --build
python3 -I -B -S -bb trial.py --audit
python3 -I -B -S -bb trial.py --check development
PYTHONHASHSEED=280173 python3 -B -S trial.py --measure development --out local.json
python3 -I -B -S trial.py --choose local.json --out local-choice.json
python3 -I -B -S trial.py --verify local.json
python3 -I -B -S trial.py --replay local.json
~~~

The portable verification command recomputes full walks in Python, checks stream and answer digests and validates the schedules. Replay also builds the extension and repeats all methods and work counts. Neither reconstructs the original elapsed time. Comparisons use new instances for each round, with native modules loaded before timing. Each applicable factory compiles the table anew inside the clock.
