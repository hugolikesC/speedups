# Reading affine assignments as integers

A single literal assignment or increment changes one row of the identity matrix. Other blocks start with one power of 2³² per input variable. The constant occupies the units position. Addition and subtraction of these integers represent the same operations on coefficient rows. Every permitted product has a constant operand, so ordinary integer multiplication scales the entire row.

Python retains the full integer even when intermediate coefficients exceed a digit. Only the final coefficients need to fit. Adding 2³¹ in each position puts every signed coefficient between zero and 2³² − 1. Flipping each high bit then gives signed 32-bit fields in the requested order.

The reader splits simple expressions at operator boundaries and uses a stack for parentheses. It collects simultaneous right sides before updating any name. Later lines read those updates. All storage belongs to one call. The shortcut assumes the specified grammar and coefficient bounds. It does not validate arbitrary Python.
