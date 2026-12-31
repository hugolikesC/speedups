# Checked jumps for affine schedules

Try evaluates requests of 64 steps or fewer directly. For longer requests it probes up to 32 whole periods, saving checkpoints at period numbers 0, 1, 3, 7 and so on. Moving the checkpoint lets early resets settle.

Write one period as F(x) = Ax + b. Suppose states p periods apart differ by v and their successors also differ by v. Then Av = v. Every later pair p periods apart has the same difference. From the checkpoint, replay the remainder modulo p, add the skipped block count times v, then run any partial period. Adding two equal halves and correcting for odd counts permits translations wider than 64 signed bits.

Without a match, binary powering costs O(d³(s + log n)) operations and O(d²) space for d fields, s steps per period and n periods. With field magnitudes through 2³⁹, original rows fit by the coefficient bounds. Other rows use checked arithmetic. Unsafe intermediates can force refusal even for representable answers.
