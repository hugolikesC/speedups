# Stencil carriage travel between service checks

A stencil shop forecasts motor travel over a given number of carriage moves. Each state is a stop in a saved punch program. Each move adds the distance along both axes in hundredths of a millimetre. The result gives the final stop and combined axis travel. A diagonal move counts motion on both motors.

Each sheet starts at a datum. The carriage punches successive rows in alternating directions and returns to the datum for the next sheet. Registration and service restart paths merge at a reference mark before joining the repeating route. Programs use different pitches and grid dimensions. A partial last program can have a shorter row or only a parked carriage.

Queries often revisit one program from different stops. Longer forecasts preserve those starts. The model excludes acceleration, punch force, sheet handling and elapsed time.
