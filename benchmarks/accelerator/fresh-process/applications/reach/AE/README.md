# Returning to a film review checkpoint

Each vertex represents inspection of one scanned frame. Up to four independent reels have nearly equal lengths, each with a forward path through every frame. Optional controls skip a frame, revisit one of the last three, or inspect the current frame again. Two actions can lead to the same next frame.

Requests ask whether a target is reachable from a saved checkpoint, including the checkpoint itself. Sources are drawn uniformly from reel starts and one bookmark near the middle of each longer reel. The target comes from the same reel with probability 7/8 and otherwise from the whole archive. The model omits transfers between reels.
