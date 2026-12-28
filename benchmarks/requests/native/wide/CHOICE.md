# D is the fixed query candidate

The [published rule](PLAN.md) uses the sum of 50 complete stream medians on CPython 3.13. All six native methods passed the checks on Python 3.10, 3.13 and 3.15. None was withdrawn. The [machine-readable choice](choice.json) identifies the exact [D source](D/queries.c) and the development record.

| Method | CPython 3.13, ms | CPython 3.15, ms |
|---|---:|---:|
| Released Masked | 238.144 | 195.628 |
| A | 241.135 | 199.160 |
| B | 235.964 | 201.866 |
| D | 233.117 | 202.092 |
| E | 252.874 | 205.110 |

[D](D/README.md) allocates a cache cell when a question is reached and switches to a pointer array as the index fills. It won only 17 of 50 individual streams against Masked on 3.13. A small number of longer streams can change a sum. Masked won the aggregate on 3.15. This choice determines the transfer comparison and does not justify changing the released implementation.

The [3.13 record](development-313.json) and [3.15 record](development-315.json) include direct C, trusted Python and a control with a different role in each group. See the [resumption protocol](RESUMPTION.md) for the distinction between the archived examples and the [additional test](confirm.py).
