# Data demand in a film preview carousel

A catalogue editor compares starting cards for autoplay. One step plays the current preview and selects the next card. Each catalogue has a repeating featured shelf. Other collections can repeat locally, lead into a featured title or continue on a related shelf. Card numbers follow import order, independently of playback order.

Synthetic durations and encoding rates determine clip sizes. Each play adds the clip, artwork and captions to the data total, then subtracts an allowance of 640 kibibytes per second of playback. A positive total indicates excess demand in kibibytes. Each reply also identifies the next card.

Editors compare neighbouring cards at the same playback limit and occasionally repeat a request. The model assumes each replay fetches the full clip again. It measures aggregate demand and omits caching, network stalls and changes to the catalogue during a run.
