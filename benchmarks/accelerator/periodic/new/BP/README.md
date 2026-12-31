# Accounting for dissolves on a livestream

A 30-frame-per-second news stream has played a countdown and queued an opening title. Each tick appends one clip. The repeating playlist contains reports, weather and a station ID.

The first three fields locate the current clip’s first frame, first fully visible frame and exclusive end. That end counts elapsed program frames. The last two fields total source footage and unblended footage for clips whose outgoing transitions are known.

An overlap of D frames starts the next clip D frames before the old end. It becomes fully visible at the old end. The outgoing clip contributes its full length to source footage. Only frames from its first fully visible frame up to the incoming start count as unblended.

Clips outlast both adjacent dissolves. Playback assumes fixed lengths and no dropped frames. The linear part is unchanged by squaring, so repeated composition adds offsets with at most linear growth.
