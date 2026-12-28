# Departure slips for a model railway open day

A club prints a slip for each stop on each train's working timetable. The roster gives each train code and its release time from the yard in model minutes after midnight. Each draft contains one complete byte sheet per train in roster order. A line such as `STOP 09:00 P1 run=2 dwell=4 Bay` gives the published departure, platform, journey minutes from the previous stop or yard, minimum stay and station sign.

A train released at 08:58 reaches Bay at 09:00 and finishes its stay at 09:04. The slip reads `R7 | Bay P1 | 09:04 (+4 min)`. Every departure is the later of the published time and the previous departure plus travel and dwell. A delay can reach subsequent stops until a gap in the timetable absorbs it. The reply for each draft contains every slip as bytes, ordered by train and then by stop.

## From sheets to graph edits

The ordinary implementation compiles the byte pattern once, uses findall on each sheet and carries the departure forward along each route. The integrated version uses search to obtain the six captured fields per stop. The first draft binds these fields to graph inputs. Later drafts compare matching rows and submit all changed captures in one edit batch. Comparing capture values keeps a longer station name from making every later row look edited when its byte offsets shift.

The graph converts the published clock to minutes, calculates when each train is ready to leave, selects the departure and formats the slip. A platform or sign edit affects the slip alone. A time edit can propagate down one train's chain. The graph can stop propagation when a departure stays equal.

## Scope and costs

Each draft keeps the same trains and number of stops per train. Stop position identifies the graph slot. The sheets use LF line endings, same-day times, single-digit platforms, one or two digits per duration and station names of up to 31 ASCII letters and spaces. Trains have independent schedules. Platform assignments are display text.

Each stream has 24 drafts of ten eight-stop sheets. A local revision changes one stop, leaving nine sheets eligible for search reuse. Turnover replaces the working timetable across the layout. Full scans can then compete with storing matches, comparing rows and maintaining the graph. Compiling the graph costs work up front, and every draft still returns the complete result. Direct search mode retains the explicitly requested graph. Verification checks search results, and the example checks the complete slips separately.
