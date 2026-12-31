# Calibrating score weights in rhythm training

A rhythm trainer tests every possible tap time in a window of n milliseconds. It adds the scores for taps at integer milliseconds from zero through n minus one. The aggregate measures how generous a scoring preset is across the window. Actual players may concentrate their taps around the cue.

A tap exactly on the cue earns 100 points. Other taps within the inner tolerance earn a smaller award, including the boundary. The outer band gives partial credit and excludes its far boundary. Misses lose points. A drill targeting early or late taps doubles both rewards and penalties on that side. Perfect taps count once.

Squared timing error gives the two symmetric bands and a single exact match. Seeds vary the cue, widths, points and emphasis. Large synthetic windows test integer precision when neighboring timestamps have different scores.
