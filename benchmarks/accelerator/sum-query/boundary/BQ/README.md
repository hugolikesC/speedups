# Scheduling loop pedal bank restores

A test technician needs the total bench time in milliseconds to restore
and audition saved loop banks, one trial at a time.

Each job specifies a collection number, repetition count, audition time
and reset time. Each bank lists its collection, simultaneous tracks needed,
clip count and total recorded seconds across all clips. Each pedal lists
its track capacity, fixed restore overhead, time per clip and time per
recorded second. All time charges use milliseconds.

A job tests every arrangement in its collection on every pedal with
enough tracks. Each repetition includes restore, audition and reset.
Identical pedal profiles still represent separate units.

Compact arrangements fit more devices than expanded ones. Earlier
collections attract more requests. The synthetic model assumes compatible
file formats, sufficient storage and constant transfer rates. It excludes
parallel testing, retries and operator delays.
