# One pass over an actual file

Can one installed command read an ordinary Python byte loop and a new file, check the arithmetic and compete with a purpose-built reader on the first request? The [range loop study](../first-process/native/hybrid/binding/ordinary/command/PLAN.md) generated each input inside the calculation. Here the input must be read from a separate file. No saved table, prepared index, warmed worker or previously compiled version of the application is available to the generic command.

## Development cases and controls

The [twelve development cases](examples) are small synthetic problems. Each file contains a function over bytes, followed by a separate hand-written control. Python builtins, regular expressions and other standard-library methods are allowed in the control. The [C adapter](cc_bytes.py) translates a trusted function into a separate executable for the file. Compile it with checks first and verify every answer before using the unchecked build for comparison.

An independent contributor prepared twelve more source files. Their ordered checksum list has SHA-256 `efc8c4562464948acc53d2f1bfb77c27c291e2587be11fd6e34578b9b81dfa20`. The integrator will freeze the implementation and comparison before looking at the files. Treat any unsupported case as a coverage loss. Preserve any mismatch. Include short jobs, the fastest Python control and dedicated C executables when reporting the results. These cases only test a restricted family of byte scans.
