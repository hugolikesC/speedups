# Checking a complete Markdown tree

This comparison runs the original project link convention with four path resolvers and two regex compilers. Each of the eight methods does its own directory walk, UTF-8 reads, extraction, decoding and checks. The ordered output retains every page and link occurrence, including duplicates. [The plan](PLAN.md) describes the fixed inputs, clock boundary and interpretation.

## Check the evidence

Use Python 3.10 or later on POSIX in a trusted checkout. Run commands from this directory. No extra packages are required.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S trial.py --verify py313.json py315.json
python3 -I -B -S tables.py
~~~

The stand-alone checks exercise both package implementations with synthetic trees, malformed links, decoded targets, missing names, repeated links, page order, source drift and a counting function in place of a clock. They never invoke Git. The offline verifier checks the source manifest, old fixture metadata digests, canonical record encoding, method orders, raw positive integer nanoseconds and consistency of the recorded inventories. The table command verifies its inputs and supports `--check RESULTS.md` for an exact comparison with a saved report.

To rebuild the actual trees, use a local copy of the project with the three historical Git commits and blobs available. Shallow or partial clones can lack these objects. The existing fixture builder uses local `ls-tree` and `archive` operations with Git protocols and lazy fetches disabled. It creates temporary test trees without checking out or executing the historical code.

~~~sh
python3 -I -B -S trial.py --check
python3 -I -B -S trial.py --replay py313.json py315.json
~~~

Supply `--repo DIR` to use another local copy of the same history. The package and harness still come from the source tree containing this script. Both commands rerun each variant once on every tree without recording a duration. Replay also compares regenerated evidence with the saved metadata and traversal digests. Checksums catch accidental changes. They cannot establish that a clock reading was observed.

## Record new measurements

The initial enrollment command is `python3 -I -B -S trial.py --freeze`. It pins local source bytes and the existing fixture digests in `sources.json`. It requires no Git operations. Keep that file for all recorded runs. Existing files are never overwritten.

Run each command separately on the same quiet host. Use fresh filenames.

~~~sh
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --measure --out local313.json
python3.15 -B -S trial.py --measure --out local315.json
python3 -I -B -S trial.py --replay local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json > LOCAL.md
~~~

Each tree's `rounds` contains nine arrays of method and nanosecond pairs. The first array is the excluded warmup. Every method pays for compilation of one fresh pattern and construction of one resolver per pass. A ratio above one favors the denominator. The ratio for the history sum divides the sums of medians. It is weighted toward the more time-consuming trees.

Only static trusted worktrees are in scope. The checker follows a limited link convention, performs no anchor validation and does not open linked contents to interpret them. It is unsuitable for authorizing access or checking a concurrently changing tree.
