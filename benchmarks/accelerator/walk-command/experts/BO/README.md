# Exact playback totals for photo carousels

Each album has at most 661 photos. A preview leads into a story, a story leads into the highlight reel, and the reel returns to its cover. Within each run, photos advance by one position.

For each photo we record the remaining run length, total hold time and backward jump at the end. Sparse batches fill missing suffixes on demand. Dense batches use one reverse scan. Subtracting two suffix totals gives the hold time for a partial run. When a jump preserves the run end, playback has reached the cover. Division gives the number of whole laps and the final position.

The longest run spans 462 photos, so signed 32-bit suffix totals suffice even at a million units per photo. Each answer owns an independent big integer. The solver assumes this album layout and needs linear time and space in photos plus requests.
