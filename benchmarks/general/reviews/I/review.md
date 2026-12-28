# A bounded search around the last fault

**Verdict — a niche improvement.** Predicting a failing block lost on 17 of 32 caption coverage scripts. Tracking a small range around the exact fault reduced logical search distance on all 32. For the first four previews per script, an edit-aware direct scan and the new method each made 128 range calls in total. Search distance fell from 309,234 to 78,085 positions. Including the fifth, corrected preview reduced the saving to 35.2% and added 32 calls. A tuned fixed window did slightly better. Native search can process many bytes together, so these counts leave wall time open.

## What the caller must know

The input is an immutable snapshot with a pure, total `find(a, b)` returning the first bad index in the half-open range or −1. Only the Boolean “all valid” is observable. Requests retain their original order. This cannot preserve a request for the earliest error, exception order, validation side effects or a list of all faults. A fast range operation yielding coordinates is a stronger interface than a list of opaque Boolean callbacks.

Here each fresh three-minute timeline already has one status byte per frame at 60 fps. Code 255 means unresolved caption coverage. Other codes include intentional silence. A clip placement supplies the edit origin. The calling code can choose an independent direct starting position from 0 through the length, with the end equivalent to 0. For example, if problems tend to follow the edited clip, start at its origin and wrap once.

```python
from independent import Window

check = Window(60, attempts=4)  # one instance per sequence

def can_export(status, edit):
    return check(len(status), lambda a, b: status.find(b"\xff", a, b),
                 origin=edit, start=edit)
```

## Why the allowance holds

The direct search discovers an offset from the origin on its first rejection. On subsequent calls translate this offset to the new origin. An absent or out-of-range prediction uses the direct order. With remaining allowance *r*, try a window centered on the prediction. Clip it to the snapshot and cap its width by *r*, the length of the first direct range and a fixed limit. A hit at index *i* in a window beginning at *a* proves rejection on the current input. Save its offset and subtract *i − a*. A miss retires prediction for the session and runs the complete direct check immediately. No snapshot or answer is cached.

Choose the limit as `max(1, B // attempts)` for a positive estimate of the number of predictions. Each hit spends less than this limit. If the starting budget B covers the estimate, each of those attempts retains room for the full limit unless prediction already retired. The default estimate of one simply spends from the remaining budget. An incorrect estimate affects opportunity, never the answer.

Count **distance** as positions through the first hit in each submitted range, or its full length on a miss. **Span** counts the entire submitted length even on a hit. Each point read contributes one to both. Neither measure describes physical memory traffic.

A hit costs one range, spans at most the first direct range and has distance *i − a + 1*. Even if an unseen earlier failure exists, direct distance is at least one. The debit therefore covers any excess. A miss adds at most the remaining allowance to both measures and adds one range call. Summing gives **at most B extra distance, B extra span and one extra range call over every prefix** relative to the same direct starts. This holds across resizes, arbitrary correlations and changing origins. It gives no bound against a different start. With budget four, an eight-byte snapshot failing only at index five followed by a clean snapshot attains all three limits.

## Challenge

Run `python3 -B -bb -S independent.py` with Python 3.10 or newer. Each family uses seeds 314159 through 314190, five fresh 10,800-byte inputs per seed. In the boundary family an unknown clip-relative cut lies 12–63 seconds after the edit origin. The first four previews have one fault within three frames of that second boundary. The fifth passes. The first decision, setup and final correction are included below. Bounded methods start with B = 60, one second of frames. The shared variant budgets for four predictions after discovery, giving a 15-frame cap.

| Method | Distance | Span | Range calls | Point reads | Setup writes | State reads | Later writes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct from zero | 1,130,514 | 1,728,000 | 160 | 0 | 0 | 0 | 0 |
| Direct from edit | 654,834 | 1,252,320 | 192 | 0 | 0 | 0 | 0 |
| Blocks in order | 654,834 | 659,040 | 10,984 | 0 | 32 | 160 | 0 |
| Blocks with guard | 597,594 | 601,800 | 10,030 | 0 | 32 | 160 | 80 |
| Relative point, start zero | 1,042,304 | 1,576,928 | 146 | 128 | 96 | 448 | 146 |
| Bounded from zero | 539,935 | 694,794 | 192 | 0 | 96 | 448 | 256 |
| Fixed 13 from edit | 424,005 | 577,844 | 224 | 0 | 96 | 448 | 160 |
| Fixed 60 from edit | 427,813 | 583,860 | 224 | 0 | 96 | 448 | 160 |
| Bounded from edit | 424,915 | 579,774 | 224 | 0 | 96 | 448 | 256 |
| Shared from edit | 424,165 | 578,100 | 224 | 0 | 96 | 448 | 256 |

The point and fixed-width controls in the table track relative offsets and retry after misses. The original guard tries the last failing one-second block in circular order and disables prediction after an extra losing check. It reduces aggregate distance yet loses to plain blocks on a majority of scripts. A direct suffix and prefix search combines thousands of block calls. Using exact offsets tolerates crossing a block boundary. Moving the fault to mid-block brings the block guard close to the shared method in distance, 426,834 against 425,125, but still costs 7,176 range calls against 224.

The 13-frame competitor uses the known jitter bound. Two offsets can differ by six. It wins by 160 positions over the shared budget here. A wider test with ten frames of jitter changes the ranking. Anchored widths 13 and 60 cost 531,725 and 427,787 respectively. Leaving the budget unshared costs 467,556. Sharing it costs 575,668 and loses to anchored direct on 9 scripts.

The 32 boundary scripts missed a failure mode. With jitter −3, −3, +3, −3, the unshared budget shrinks from 60 to 30 to 9. The last prediction then reaches only four positions left and misses. Enumerating all 2,401 four-preview trajectories found 16 early retirements. Sharing the budget gave zero. Every 15-frame window covers seven positions in either direction, enough for the largest possible shift of six here.

## Where direct execution wins

* On scattered faults, the zero-start bounded method lost all 32 scripts, costing 1,072,256 positions against 1,070,351 direct. With the edit start, sharing also lost all 32, costing 1,048,751 against 1,048,271 direct and adding 32 calls.
* Adding a fault at frame zero on previews two through four hides a cheaper rejection. The zero-start method still finds the moving fault and spends the entire 60-position allowance on every script, totaling 539,935 against 538,015 direct.
* With a stationary absolute fault and moving edit origin, a single absolute point prediction costs 496,324 positions across 64 ranges and 128 point reads. The bounded zero-start method costs 943,971 and loses to direct in 31 scripts despite a small aggregate saving.
* On clean inputs all scans cover 1,728,000 positions. Direct uses 160 calls, anchored direct 320 and the original block guard 28,800.

Use direct membership for isolated requests or absent locality. Choose an origin from existing metadata before inspecting results. For the boundary family a simple break-even model requires the value of 230,669 positions saved by sharing over anchored direct to exceed 32 extra range calls, 32 plan constructions, 96 initialization writes, 448 state reads, 256 later writes and the arithmetic and branches for 128 predictions. No extra scan discovers the offset. Building a status array solely for the check could erase the saving.

The script reports wins, ties and losses in distance against the reference named in each row. It compares all saved, indexed Boolean replies against byte membership after discarding each plan. Checks include 64 changing-length sequences, two tight examples and 360,768 local transitions over every fault mask up to length five, varying anchors, prior offsets, width limits and budgets. Only `first` and `Window` are needed for reuse. The counters omit input generation, harness setup, instrumentation and the independent oracle. Short-circuiting and testing a past failure first are familiar techniques. No novelty is claimed.
