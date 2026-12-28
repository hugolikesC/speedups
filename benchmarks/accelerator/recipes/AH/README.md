# Preparing model railway timetables and station labels

A club makes route cards for a running session. Each confirmed departure needs one label showing the station and platform. Volunteers print six identical labels per sheet. A departure without a platform goes into the allocation queue and starts consuming labels only once assigned.

After each revision the club wants the four largest outstanding jobs. The reply lists each station, duty, quantity and estimated minutes. Assigning platforms costs two minutes per open departure. Printing costs two minutes of setup per station and platform plus one minute per missing sheet. Jobs with no work disappear, so a reply can be empty. Ties follow station order, then assignment before printing for A, B and C in that order.

## Input

A payload contains a nonempty ordered tuple of unique station names without slashes and a tuple of complete frames. Each frame supplies a timetable in bytes and three nonnegative counts of ready sheets per station, in the same order. The stock figures cover A, B and C respectively. Each frame is a snapshot. Selecting a job does not consume stock.

Each departure occupies one line such as `09:14  R023  b  MIXED GOODS`. The third column contains exactly one of `a`, `b`, `c` or `?`. These bytes are reserved exclusively for that column. The last mark means the platform is still open. An empty timetable is valid.

## How the operations fit together

Each station has its own document pipeline. Four byte counts add exactly across any split, even inside a line. The next stage keeps the open count and rounds each platform total up to whole sheets. Rounding after merging matters. Two fragments with three A departures each require one sheet together.

These requirements and the reported stock become watched fields. A stable list contains four candidate jobs per station. Each candidate reads its station requirements. A print job reads stock only when its platform needs labels. The next stage converts outstanding quantities to minutes. Ranking returns positions, so the example looks up details for at most four winners and drops any with zero work.

The local stream edits two parts of the current plan per frame. Unchanged station documents can be reused. Even a platform change can leave sheet requirements unchanged. The turnover stream replaces the session plan and stock at every station.

The ordinary implementation counts the same marks afresh and stably sorts just the outstanding jobs. Byte counting and sorting a short list are cheap. Comparing snapshots, maintaining watched fields and updating the ranking can cost more, especially when most stations change together.
