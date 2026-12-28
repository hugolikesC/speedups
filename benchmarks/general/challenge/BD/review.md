# Repairing edited stateful scans

For any small deterministic machine with additive integer contributions, an
input byte can be replaced by its column of transitions. The competitor keeps
these columns and a path of references to the chosen (exit, fee) pairs. A
repair can subtract old fees directly and stop when the exit rejoins the old
path. Even a substitution with identical current effect must install the new
column, since a later prefix edit can change its entry state. This approach
trades compact bytes for two lists of references. Length changes move their
tails, and a persistent state difference can require a full suffix walk.

The strongest challenge to a general speedup is a long quoted line. Without
escapes or newlines, quote parity is a suffix XOR. The competitor packs the
post-character parity into byte lanes of a signed integer. Its sign gives the
final state. A second integer marks commas, so counting set bits outside the
odd lanes gives the total. A quote toggle flips the suffix in one integer
operation. The underlying work still scales with the number of integer limbs.
A resize, escape or newline triggers a fresh scan of the edited input and a
permanent return to the general method. This specialization cannot be assumed
for arbitrary state machines.

Run `python3 -B check.py /path/to/trial.py` with the reviewed submission. The
checks compare all replies and their exact types, including empty streams,
arbitrary bytes, boundary edits, quote inversions and the change of method.
No elapsed-time conclusion follows from these checks.
