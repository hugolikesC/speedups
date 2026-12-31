# Trim changes between interview microphones

An editor considers switching between two aligned recordings of an interview.
The timeline has n markers spaced 50 milliseconds apart. Each microphone
has a linear gain automation ramp. The seed selects its initial trim and
signed change per marker in hundredths of a decibel.

For each finish marker the editor considers every start up to and including
that finish. Equal markers represent a hard cut. Earlier starts allow a
crossfade. Each candidate contributes the squared difference between the
outgoing trim at the start and the incoming trim at the finish.

The sum is the numerator of the mean squared endpoint change across equally
weighted candidates. It measures control settings. It cannot predict audible
discontinuities without the recorded signals. Large synthetic timelines
extend the ramps beyond practical mixer limits.
