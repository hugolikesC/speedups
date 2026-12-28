# Choose exhibit labels for timed gallery displays

Museum staff preview an exhibition of landscape prints on two gallery displays. Each exhibit has a catalogue essay and a short card. The editor reports which text to show, the whole seconds needed to read it and the spare seconds in its slot. A negative margin flags a card that still needs trimming.

The initial catalogue pairs unique text IDs with ASCII bytes. Each frame supplies edits followed by display requests. An edit names a text, a half-open range of byte offsets in its latest version and replacement bytes. Each request names an essay and card, a positive reading pace in words per minute and a positive slot length in seconds. Reading time is 60 times the word count divided by the pace, rounded up. The essay wins if it fits, including an exact fit. Replies keep request order and duplicates.

Each text has its own weighted scan. It counts transitions from ASCII whitespace or the start of the text into a word. Changing the hyphen in `hand-printed` to a space adds one word even though both halves of the word are outside the edit. The scanner can reuse untouched regions when it knows how they behave from the incoming state.

The latest word counts become fields in a watched display plan. Each request reads the essay count first. Only a slot too short for the essay depends on the card count. A change to a card can therefore leave some slots for that exhibit unaffected. Edits preserving a count leave the corresponding field value unchanged.

The local stream revises individual labels under a stable schedule. The turnover stream replaces three pairs of labels and revises the display schedule at each update. Both start with a preview of the same catalogue. The ordinary implementation splices private byte arrays, recounts only edited texts with `split()` and evaluates every slot. Building one scanner per text and tracking dependencies can cost more than this simple approach, especially for short cards, wholesale replacements or constantly changing requests.
