# Restoring zoom levels for recorded atlas tours

This application uses the `stock` operation from trial CO to reopen eight
independent map tours at their final zoom levels. Each tour supplies its
starting level and a complete byte stream of relative camera commands.
Levels range from 0 to 12. Codes 1 through 3 zoom in by that many levels.
Codes 4 through 6 zoom out by one through three levels. Code 0 returns to
the overview. Every tick stops at the nearest limit if it would go past it.
The answer is a tuple of final levels in tour order. No intermediate frames
or camera positions are needed.

## Traffic

The ordinary case records 90 to 130 gestures per tour. A scroll gesture
produces one to five consecutive ticks of the same direction and magnitude.
An overview command replaces a gesture with probability one in 24. These
bursts model sustained scrolling and can hit a limit partway through a move.

The adverse case follows 170 to 230 changes of destination within levels
3 through 9. Each change uses steps of up to three levels and shortens the
last step to land on the destination. Directions and lengths depend on the
two destinations. There are no explicit resets or prescribed cancelling
pairs. Replaying the same commands from one level higher keeps every
intermediate level one higher. This proves that even the whole sequence
can retain a distinction between starting states.

## Specialist

For a suffix, the output equals the incoming level plus a shift, clamped
between two bounds. The bounds are the outputs from levels 0 and 12.
Initially the shift is zero and the bounds are 0 and 12.

Prepending a zoom-in tick of size d adds d to the shift. The high bound
stays fixed and the new low bound is the old suffix applied to d.
Prepending a zoom-out tick subtracts d from the shift and moves the high
bound to the old suffix applied to 12 minus d. The low bound stays fixed.
These updates preserve the clamped form. Equal bounds settle the answer.
An overview command also settles it because the suffix receives zero.

The specialist inspects up to 32 trailing ticks this way. If the result
still depends on the prefix, it finds the last reset in that prefix and
replays the remaining prefix from the appropriate start. It then applies
the suffix once. The first such fallback with a nonempty prefix builds a
seven by thirteen transition table shared only within that call.

The cutoff bounds the reverse work. It can leave a long forward replay
even when a few more reverse steps would settle the answer. The worst
case takes linear work and can copy a linear number of bytes for a prefix
slice. The clamped shift argument applies to bounded additive commands.
The other two operations have a separate forward replay for compatibility.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
The checks compare complete answers and types on both seeds, reversed
tour order, all three-command sequences from every starting level,
boundary lengths, resets, empty histories and retained answers.
