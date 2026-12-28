# Route WAV clips by channel tag

A sound editor imports a list of filenames and assigns each clip to a mono, left or right lane. A mono take has one file ending in .M.wav. A split stereo take has separate .L.wav and .R.wav files. The result is one letter per list entry in the original order. A partial selection can include just one side of a pair.

The synthetic session number comes from the seed. Each reel holds up to 64 takes. The reel and take numbers identify a recording within the session, and the letter distinguishes its files. Even when a sound description repeats, those fields keep every generated filename distinct.

The four characters of .wav put the channel letter exactly five positions from the end. The single-item function indexes that character directly. The batch function constructs one itemgetter for the same position, passes it to map and collects the tuple. It needs one access per entry and constant auxiliary space beyond the result. Repeated filenames require the same work as fresh ones.

Constructing the getter and iterator can cost more than direct indexing for a tiny selection. Both functions assume the editor has enforced the naming convention. Longer channel tags or a different extension length would require a different parser.
