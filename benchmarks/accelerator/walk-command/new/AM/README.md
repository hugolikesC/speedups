# Counting byte traffic in a sprite interpreter

A preview tool estimates how much data a toy animation program moves during a fixed number of instruction dispatches. A state is a program counter. Every instruction fetch costs four bytes. Property updates read and rewrite a field. Blending reads two RGBA pixels and writes one per sprite pixel, adding twelve bytes per pixel. A frame yield pays only for its fetch.

Each actor has a repeating rest animation or a parked pose. Actions can return directly to rest or continue through an earlier action. This lets several entry points share a finishing sequence. Most previews start at clip entries, some at frame boundaries and others at suspended instructions. A shortened final frame fits the available program space.

The counter measures logical traffic. It ignores caching, clipping and compression. Control flow is fixed, so input events cannot interrupt playback.
