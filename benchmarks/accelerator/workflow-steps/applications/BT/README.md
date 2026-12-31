# Seeking through sprite animations

An editor previews a sprite at a future tick. The answer gives the frame to display and the signed horizontal displacement in sixteenths of a pixel. Each tick applies the current frame's motion before moving to the next frame. A zero-length preview keeps its starting pose and moves nowhere.

Each sprite sheet contains a held pose, a rocking idle or a walking cycle. Sideways sway cancels over one cycle. Walkers also advance at a fixed average speed to the left or right. Short clips accelerate from rest or slow down from a faster approach. They join a shared cycle at either foot position.

Some previews start at clip boundaries and others resume partway through. Changing the preview horizon preserves the animation and starting frames. The model assumes a fixed tick rate and uninterrupted playback. It excludes collisions, user input and transitions between sheets.
