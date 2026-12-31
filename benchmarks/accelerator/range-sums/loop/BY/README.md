# How long does a drummer’s warmup take?

The result is total metronome time in milliseconds across n practice sessions. The drummer adds one level per session and revisits every earlier level. At level j, starting with zero, each tempo setting includes a count-in followed by j + 1 bars. The drummer starts slowly and shortens the beat by a fixed number of milliseconds at each change, reaching the target period on the last of 2j + 1 settings.

Pairing settings from opposite ends gives a mean beat period of the target plus j increments. Multiplying by the beats per setting gives a quadratic in j. Level j occurs in n − j sessions. The specialist sums the resulting powers of j exactly with one final division.

The model excludes breaks, missed beats and setup. Large session counts test integer arithmetic well beyond the length of a realistic rehearsal plan.
