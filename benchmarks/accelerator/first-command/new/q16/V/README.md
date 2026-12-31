# Temperature schedules for ceramic studios

A studio reviews the programmed settings of its clay drying cabinets. Each cabinet has a reference temperature. One state represents the next control interval. Its charge is the signed difference between the setting and the reference in tenths of a degree Celsius, multiplied by the interval length in minutes.

Cabinets repeat daily or weekly calendars. Staffed hours use a higher setting, a transition precedes opening and closed hours use a setback. A delayed opening or extended shift holds a setting temporarily before rejoining the calendar. Requests begin at saved phases, opening times or the start of a hold.

Each answer gives the next phase and cumulative offset in tenths of a degree-minute. A request counts intervals, which can vary in duration. These synthetic schedules omit sensor feedback, humidity and thermal lag. The aggregate describes controller settings and cannot predict how quickly clay dries.
