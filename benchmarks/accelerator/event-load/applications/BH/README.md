# Stage lighting demand across a performance

A theatre wants to know how many show ticks the programmed lights spend at each nominal wattage. Each cue adds watts from its opening tick up to the closing tick, excluding the latter. A negative cue dims part of an active front wash.

Two front banks alternate across scenes, allowing a brief overlap, a direct cut or a dark pause. Each scene includes backlighting and a focus interval with a reduced wash and one or two spotlights. Up to six short accents close the scene. The console exports cues by track, so their start times can run backwards.

The generator stops at the requested cue count and rounds all boundaries to a shared timeline. Coarse resolutions can collapse short pulses. The dense reference scans every tick and is suitable only for short timelines. This model omits continuous fades, standby consumption and electrical transients.
