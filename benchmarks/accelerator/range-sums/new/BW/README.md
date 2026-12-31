# Testing song duration windows

A playlist editor filters songs by catalogue duration. During playback each song overlaps the preceding one by a fixed number of seconds. The test measures how closely each eligible song's added playing time matches the midpoint of the requested window.

The synthetic catalogue starts at 120 seconds and contains one song at each evenly spaced duration. Spacing is even, so every midpoint falls on a whole second. The generator varies spacing and overlap. The common starting duration cancels from the timing error.

The loops select the upper endpoint, a song at or below it, then a lower endpoint at or below the song. Each eligible pairing of song and inclusive window contributes its squared error in seconds squared.

The total weights every pairing equally. It models fixed overlap without using audio or assuming a distribution of listener requests.
