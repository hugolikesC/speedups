# Timing museum previews across shared trails

A gallery contains at most 120 clips plus eleven leftovers. Commentary trails eventually join its highlights loop. Previews of up to eight clips use a direct loop. For longer previews the solver records unseen clips and cumulative drift until reaching a repeated or indexed clip. A sparse dictionary avoids allocating a catalogue index when even 131 clips per request would leave entries unused.

Each path records where playback first wraps around the discovered loop. At a join, the new endpoint and the old clip represent the same instant. Their coordinate difference aligns the paths and their prefix difference aligns the drift. The first wrap is a safe reference even when a trail joins midway through a lap.

After that wrap, division counts complete laps and a prefix difference gives the remaining drift. Earlier stops may cross several indexed trails within the 131-clip bound. Each clip is indexed at most once. Larger galleries could make those crossings expensive.
