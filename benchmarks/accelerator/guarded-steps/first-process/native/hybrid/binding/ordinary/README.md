# One ordinary Python loop from source

For a standalone command, try [LoopRun](command/README.md) and see the [first-launch comparison](command/RESULTS.md).

`instant_loop.run(source, name, *args)` evaluates one trusted integer function with a single range loop. Call `report` with the same arguments to obtain the value and a breakdown of the iteration count. See [the results](RESULTS.md) for where the translation paid for itself.

~~~python
import instant_loop

source = b"""def total(n):
    s = 0
    for i in range(n):
        s += i * i
    return s
"""

print(instant_loop.report(source, "total", 1_000_000))
assert instant_loop.run(source, "total", 1_000_000) == 333332833333500000
~~~

On this example the engine checks five iterations and proves the other 999,995. That count is specific to this input and engine version. Direct arithmetic is usually faster for very short loops and when a closed formula is already available.

## Input contract

- Use a trusted, isolated, valid Python source file as ASCII text or bytes without an encoding declaration. The module contains ordinary function definitions and an optional description. Choose a single function by name. No module initialization, global state, decorators or dynamic default expressions. The caller promises the usual builtins.
- The selected function takes plain positional signed 64-bit integers. No annotations, default arguments, captured variables, keyword-only arguments or variable argument lists. Use local integer assignments, optional branches, one outer `for` over builtin `range` with one to three arguments and one final integer or tuple return. Never reassign the index inside the loop.
- Supported arithmetic includes `+`, `-`, `*`, `//` and `%`, sign operators and conditional expressions. Comparisons and short-circuit conditions are allowed in tests. The code handles simultaneous tuple assignments. The original run and the lowered expressions must fit checked arithmetic. The engine can reject a mathematically valid result if it cannot prove the safety or types of intermediate operations.
- No collections as inputs, indexing, function calls in the arithmetic, side effects, exceptions as control flow, arbitrary live callables, additional loops, `break`, `continue` or early returns. Use at most 100 million iterations and respect the [engine limits](../../README.md). A loop temporary without an initial value must be assigned before each use within the same iteration. A variable needed after the loop must be present before the loop or be its index.
- This is a small interpreter for an agreed input language. It assumes trusted code and makes no attempt to validate all Python semantics. Unsupported operations, arithmetic failures and invalid inputs can raise exceptions. Keep an ordinary path for any programs outside the contract.

## How it works

The [translator](instant_loop.py) uses the CPython syntax tree. It evaluates the initial integer assignments, forms the iteration range once and emits a restricted state transition. A variable that is already defined and used or changed by the loop can be carried through that state. Locals get new names to avoid collisions with generated registers. Simultaneous assignments use separate temporary values. The loop ordinal is omitted when the body never reads the index. A wide stride can use the actual index to prevent an artificial overflow of ordinal times stride. After the engine returns, the translator restores the index when appropriate and evaluates the final expressions.

## Test and repeat

Build the [direct binding](../README.md) into a new directory. Copy `instant_loop.py` into that directory for a local install. From this directory, with `../local` as the installation directory, run the following commands.

~~~sh
python3 -IBS -bb test.py ../local
python3 -IBS -bb audit.py verify --engine ../local
python3 -IBS -bb audit.py tables
~~~

The [replay](audit.py) executes the trusted [application files](applications) as Python. The final command only checks the observations and regenerated reports. Collect new observations in another folder with `python3 -IBS -bb collect_loops.py 1 ../local scratch` and repeat using pass `2`. The collection process uses a clean copy of the generic translator in both modes.
