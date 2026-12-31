# Rail freight handoffs against the timetable

A transfer yard compares wagons awaiting collection with the published plan. Each arriving train brings two to seven groups for onward services. Groups share the inbound delay. Their sizes and shunting order determine when each group is ready.

Four receiving routes collect every one to three hours. Each collection has one timing adjustment shared by all groups using it. Late groups can miss a connection, while early arrivals may catch the previous train.

A late handoff adds the group size from its scheduled transfer until actual collection. An early handoff subtracts it from collection until the scheduled transfer. The histogram counts ticks at each signed difference in wagons.

Ticks sample the start of equal reporting intervals across whole days. Brief differences can disappear between samples. The model assumes sufficient outbound capacity and excludes changes in inbound inventory itself. The dense reference only suits short timelines.
