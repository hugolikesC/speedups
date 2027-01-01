# Read one function without parsing every neighbour

**Making a wrapper and using it once in a running interpreter fell from an average of 28.85–30.13 ms per function to 1.00–1.38 ms in the largest generated files.** The aggregate ratio against version 0.37 was 21.79–28.97×. In a newly launched interpreter the same change was smaller. A single-function file had no consistent advantage.

[Full timing tables](TABLES.md) · [Sample records](measurements) · [Plan](PLAN.md) · [Short account](SUMMARY.md) · [Using the library](../../../../docs/loops.md)

## Which time changes?

An application can put a ten-line function among hundreds of other definitions. Even when the module was already imported, the old wrapper parsed the entire source file to find the function. Version 0.38 still opens and reads the file. It can now parse just the relevant definition. It still checks the syntax, the loaded code and the arguments.

This table compares 0.37 with 0.38. Each entry is the range across two passes on CPython 3.13.18 and two on 3.15.3, all on one Apple Silicon Mac. Values above one favour 0.38. A gain requires at least 1.10× before rounding on both passes of a given interpreter. Each ratio divides the sum of 24 medians for the old wrapper by the corresponding sum for the new one.

| Neighbouring definitions | In memory | Launch, empty bytecode | Launch, prepared bytecode |
| --- | ---: | ---: | ---: |
| None | 0.9877–1.0433× | 0.9812–1.0033× | 0.9917–1.0310× |
| 16 KiB | 4.3962–4.8799× | 1.0037–1.0583× | 1.0409–1.0770× |
| 192 KiB | 21.7866–28.9688× | 1.2066–1.2362× | 1.5161–1.6287× |

For 16 KiB and 192 KiB of neighbouring code, the new wrapper won all 96 per-function comparisons in memory at each size. At 16 KiB no launch comparison cleared the threshold on both passes. At 192 KiB both launch settings cleared it on both interpreters. Python must still start, import the module, read the arguments and print the answer. With an empty bytecode directory, Python itself still has to compile the large file at import.

The [tables](TABLES.md) also compare the new wrapper with calling the original function directly. With 192 KiB of neighbours from an empty launch, the plain functions together took 1.13–1.16 times as long as the new wrappers. These particular loops have 200,000 positions and were chosen for known arithmetic. Neither ratio predicts gains on arbitrary programs.

## Which source is safe to use?

The [screening comparison](SCREENING.md) ran 21,600 samples. Twenty-four independent readers and the whole-file control each saw 72 generated modules per pass. Time included locating and parsing the definition, including a full parse after an unusable suggestion. It omitted file access, imports, code matching and the calculation. Even a spectacular result in that comparison may say little about a first answer.

A [separate exercise](EXCERPTS.md) included tempting definitions inside strings, classes and other blocks. Thirteen readers, including the six fastest, selected a misplaced definition at least once. None of those readers ships as the library implementation.

The [selected approach](../../../../speedups/_loop_excerpt.py) uses the expected line and function name from the loaded code. It checks the preceding text for ambiguous string contexts. The last line identified by the running function puts a lower bound on the end of the excerpt. A line beginning in column zero inside a multiline expression could otherwise end the excerpt early. The source file must still be regular and at most 512 KiB. Files under 4,096 bytes and functions with more than 8,192 bytes of instructions go to the original parser.

Uncertain placement or unusable syntax sends the request to the whole-file reader. Before using a shortcut, the [planner](../../../../speedups/_loop_plan.py) compares the compiled function with the loaded code, including nested generators, constant types and variable bindings. A stale candidate that fails that comparison is ineligible. The planner never executes the extracted text. These checks are intended for trusted functions and local modules.

| Source challenge | Exact target | Declined when absent | Deferred to full parser | Wrong definition |
| --- | ---: | ---: | ---: | ---: |
| [Development](cases) | 133 | 123 | 26 | 0 |
| [Reserved](holdout) | 106 | 109 | 20 | 0 |

These 517 requests exercise the locator directly, including snippets below the production size threshold. They measure placement, without running the code in a sample. The [integration tests](../../../../tests/test_loop_excerpt.py) exercise the public wrapper and stale or changed code. Passing these checks cannot guarantee correct handling of every possible Python source file.

## How to reproduce

Start in this directory with assertions enabled. Later checkouts keep the original [0.37 reader](../release037) and [0.38 reader](../release038) alongside their shared arithmetic. The verifier checks the candidates, selected reader, sample metadata, input and source digests, answers, methods, order, recorded durations and derived tables. It does not require a new timing run.

```sh
python3 -IBS -bb audit.py verify
```

To repeat both clocks, choose a new output folder. Each combination creates a fresh file.

```sh
for python in python3.13 python3.15
do
    for pass in 1 2
    do
        "$python" -IBS -bb screen.py record --turn "$pass" --dest new
        "$python" -IBS -bb measure.py --turn "$pass" --dest new
    done
done
```

The [module generator](fixtures.py) places the function alone or among at least 16 KiB or 192 KiB of other definitions from this project. There are eight examples at the start, eight near the middle and eight at the end at each larger size. The second pass changes the surrounding definitions, location and inputs. These are generated files, with many similar definitions at the largest size. They do not represent a random sample of real modules.

The [end-to-end comparison](measure.py) uses 24 [alternative spellings](../routes/transfer) from an earlier experiment, separate from the [screening functions](../routes/applications). Both collections were already known. Each job compares the original function, 0.37 and 0.38 in three shuffled blocks. The second pass reverses both orders. All methods returned the expected answer. Both wrappers chose the same calculation, including the [timetable example](../routes/transfer/R/workload.py) that always ran as ordinary Python.

There are 2,592 in-memory samples and 5,184 launches. The first clock begins after imports and includes making a new wrapper and one call. The second starts before process creation and ends after exit. It includes imports, JSON input and printing. Empty runs disable bytecode writes. Prepared runs use bytecode created on other inputs. System file pages could be warm. Installation, creating test modules, preparing bytecode, input generation, encoding and result checks stay outside the timers.
