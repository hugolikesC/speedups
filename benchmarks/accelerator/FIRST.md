# Checking a first frame and a whole job

The [first-job checker](../../tools/check_first.py) exercises `Accelerator.first_integers` on 99 previously published applications. Each generates an ordinary and an adverse job from seed `75437891`. The checker calls the API first on a one-frame prefix, then on the complete job starting from its original fields. It does no calibration or timing.

The [independent evaluator](oracle.py) computes both stages at every position. It ranks by decreasing value, then increasing position. The expected first answer is the first row of that calculation. Each call gets fresh tuple containers. The checker compares the entire answer with exact tuple and integer types and checks that the input remained unchanged.

| Input coverage | Count |
| --- | ---: |
| Applications | 99 |
| Jobs | 198 |
| Frames in complete jobs | 6,177 |
| Positions in complete jobs | 1,045,227 |
| Positions in first frames | 34,237 |

Both modes exercise the public API with verification off and on. Native mode also calls the underlying C entry point directly. A counter around each native factory's entry point checks that each public call reaches it exactly once. For the 33 ranking applications the checker also passes the resulting positions to the package's object writer. It compares all output bytes with compact UTF-8 objects produced independently by Python's JSON encoder. The labels contain quotes, a backslash, a tab and a star.

| Complete comparisons | Portable | Native |
| --- | ---: | ---: |
| Public API | 396 | 396 |
| Public API with verification | 396 | 396 |
| Direct C entry point | 0 | 396 |
| Ranked JSON | 264 | 396 |
| Total | **1,056** | **1,584** |

## Run the checks

Use Python 3.10 or later from a trusted source checkout. Native mode builds the integer and object extensions in a temporary directory. It needs regular GIL CPython, matching development headers and a C11 toolchain on macOS or Linux.

~~~sh
python3 -I -B -S tools/check_first.py --only A B C
python3 -I -B -S tools/check_first.py
python3 -I -B -S tools/check_first.py --native
~~~

Pass `--wheel path/to/file.whl` to exercise a trusted local wheel. Use its original filename and the matching checkout. The [archive checker](../../tools/check_wheel.py) verifies package metadata, RECORD entries and package file equality before import. The first-job checker then verifies the origins of the loaded package modules. The original [application lock](sources.json) applies in all modes, including a subset run.

The final JSON line of a full run must contain the following SHA-256 digest. It covers the source lock, seed, application and traffic identifiers, scope, rank width, input and reference answer fingerprints, and hashes of the expected JSON bytes.

~~~text
31996cd6c1589b93055049ce0201520e6f6c2ad3580e7f0d6b203357c7cb6d53
~~~

The prefixes overlap with the full jobs. Repeating a check under a different backend adds execution coverage on these same inputs. This finite comparison makes no prediction about elapsed time or unseen applications.
