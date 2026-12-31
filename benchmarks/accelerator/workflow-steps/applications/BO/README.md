# Resuming a photo carousel

A gallery prepares a batch of playback cues for its displays. Each album has its own repeating selection of highlights. Visitors can start at the cover, open a story or follow a short preview. Different previews can join the same story midway through. Each story leads into a related highlight. After the entry choice, playback follows one fixed route.

A state identifies the photo to show next. Each step displays that photo for its assigned hold in milliseconds, then advances. The answer gives the next photo and elapsed milliseconds. A zero step request leaves the starting photo ready with no elapsed time.

The generator mixes saved positions with published entry points. Album cadence, captions and title cards vary the holds. Changing the horizon preserves the albums and starting positions. The model excludes pauses, manual skips and loading delays. Long runs test arithmetic beyond practical viewing sessions.
