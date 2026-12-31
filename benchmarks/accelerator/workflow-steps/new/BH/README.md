# Previewing photo frame preferences

A digital frame stores a playback direction, viewing time, fade duration and selection rule for each album. It can show everything, favorites, horizontal photos or vertical photos. An empty selection falls back to the full album. Favorites stay visible two seconds longer and panoramic shots get four extra seconds.

A preview asks which photo will be visible after a given number of automatic advances and how many milliseconds will have elapsed. Each advance charges the current photo’s viewing time and fade. The final photo has just appeared.

Queries start at an album cover, a selected photo or a library photo already on screen when preferences change. That last photo can be excluded from future playback. Its next advance enters the selected cycle.

The model uses synthetic IDs and fixed settings throughout each preview. It ignores loading delays, pauses and manual skips.
