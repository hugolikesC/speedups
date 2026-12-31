# Overlapping advertising slots

A broadcaster counts paid placements on air across independent feeds each second. The report groups seconds by that count, including idle time at zero. Each booking includes its starting second and excludes its ending second.

A seeded generator selects commercial breaks throughout the reporting window. Each cue starts a network break covering 20 to 48 feeds. One to four smaller regional groups start up to five seconds earlier. Each group schedules two to five consecutive spots lasting six to sixty seconds. The first spot covers the group. Later buyers reserve fewer feeds. A negative entry withdraws some or all placements from the preceding booking.

Records follow booking order and stop at the requested count. The generator clips slots at both ends of the reporting window. The model omits channel identities and audience size. Generation scales with records. The direct calculation stores changes for every second and suits only short windows.
