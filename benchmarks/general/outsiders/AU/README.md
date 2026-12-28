# Frame selection for display previews (AU)

A preview player needs a decision at every display refresh. A zero holds
the source frame and a one advances to the next frame. The final source
frame number and residual phase let playback continue at the next window.
This uses the `dither` operation for rational frame rates. Each round is one
refresh with a constant increment. Unlike a repeating strip of gray levels,
seek position determines both the initial phase and the starting counter.

For a source rate of A/B frames per second on a 60 Hz display, use a scale
of 60B and an increment of A. After t refreshes the frame number and phase
are the quotient and remainder of tA divided by 60B. Each independent
preview starts at a uniformly sampled refresh boundary in the first hour.
The output covers the following refreshes in order. A request may advance
at most once per refresh. Interpolation and dropped refreshes are outside
this model.

- **Ordinary** uses 24 windows of 120 to 480 refreshes at 24 frames per
  second. The cadence repeats every five refreshes.
- **Adverse** uses 36 windows of 6 to 36 refreshes for cut inspection at
  24000/1001 frames per second. The period is 1,001 refreshes. Every
  individual window ends before a full period can be observed.

The specialist computes the final count and phase by integer division.
Divide the increment and scale by their greatest common divisor g. The
discarded phase remainder modulo g is constant and cannot affect a carry.
The reduced increment visits every reduced phase once in a period. On
the first request covering a full period, build the advance pattern and
a table mapping reduced phase to starting offset. Repeat and slice the
pattern from that offset to emit all requested bytes. Shorter requests
before setup use a direct loop. The algorithm never inspects later requests.
Variable schedules use a separate direct fallback.

For period P, setup takes O(P) work and space within one call. Short
previews can leave the table unbuilt even when their combined length is
large. Emitting N bytes still costs O(N) work and may require a temporary
repeated pattern. No state survives across jobs.

Run `python3 -B check.py /path/to/trial.py` with the reviewed module.
Checks compare independent cumulative quotients, complete bytes, types and
order on two seeds, all phases for small scales, and selected edge cases.
