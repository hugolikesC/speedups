# Staffing a catered menu

A fictional caterer compares every combination of a main, a side and a dessert for one event. The seed selects 24 to 120 guests and two staffing allowances per guest. The catalog has n mains, about three quarters as many sides and half as many desserts.

Each dish records its batch count, advance worker-seconds per batch, finishing steps per plate and seconds per step. Extra components increase both preparation and finishing work. A partial batch takes the same work as a full one.

The score adds squared differences between required and scheduled worker-seconds for the two shifts. Its sum weights every possible menu equally. This treats idle time and overtime symmetrically and ignores shared equipment, shared ingredients and customer preferences.
