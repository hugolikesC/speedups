# Skipping complete turns of a photo carousel

Each album begins with a repeating reel. A story jumps into that reel and a preview jumps into an earlier story. Inside each run, photos advance by one. Only the reel jumps back to its own first photo. One forward pass can therefore assign a shared route description to every photo in a run.

Imagine numbering steps continuously across a jump from exclusive end e to destination j. The jump shifts the reel origin by e minus j. Adding the difference between the hold prefixes at e and j corrects the elapsed time. Both corrections accumulate across jumps. Once playback reaches the reel, division by its length counts complete turns and locates the next photo. Earlier stops span at most two contiguous pieces.

Indexing takes linear time and space, then constant work per cue. Sparse batches scan locally because a preview and story together take at most 16 steps and a reel holds at most 462 photos. Batches of at most four steps per cue use direct playback. Arbitrary links would invalidate these shortcuts.
