# When the standard library is already loaded

The [first comparison](../PLAN.md) gave both launchers a fresh start. This follow-up keeps all 24 cases on CPython 3.15 and changes one condition. Both parent interpreters import subprocess before the inner clock. The standard method pays for a repeated import that is already satisfied. The new method still pays its full import. Neither launcher has run a child. The outer clock includes the early import on both sides.

Repeat both turns with the original source, checked binaries, data, order, outputs, clocks, five paired blocks and thresholds. This is a sensitivity check on known tasks. Compare the new outputs with the original streams and report the outcome even if the advantage disappears.
