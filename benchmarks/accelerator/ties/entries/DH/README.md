# Sort positions and resolve ties

Store the primary keys and sort a list of positions using the key list’s lookup method. This stable sort keeps rows with equal primary keys in their original order.

Walk the positions from the front. Replace each lone position with its row. Replace each tied group with its original rows sorted stably by the secondary key. Finish the entire group crossing the limit before trimming the result. The last member of that group could rank first within it. Later groups need no secondary calls.

The keys and positions take linear space. Even a small positive limit requires a full primary sort. When secondary keys are cheap or many groups contain just two rows, scanning and copying can outweigh the work saved.
