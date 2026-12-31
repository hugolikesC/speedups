# Rehearsing ride console displays

A training console previews prerecorded graphics during a simulated ride. Each state identifies the next frame to draw. At 25 frames per second, the budget is 40,000 microseconds per frame. Each step adds the current frame's simulated rendering demand minus that budget, then advances the cursor. A query returns the next frame and the total difference in microseconds. Positive totals mean excess demand.

The archive mixes short status graphics, station sequences and animated route maps. Two title clips merge into a shared reveal before the animation repeats. A separate poster stays on one frame. Neighbouring frames share a baseline demand, with extra work on scene changes.

Reviewers compare full and half previews, repeat requests, adjust durations and jump to marked or arbitrary frames. Only durations depend on the horizon. The model excludes dropped frames and concurrent displays. All routes are synthetic and operate entirely within the preview.
