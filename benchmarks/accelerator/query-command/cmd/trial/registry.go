package main

import (
	engineAA "speedups.local/query/engines/AA"
	engineAE "speedups.local/query/engines/AE"
	engineAM "speedups.local/query/engines/AM"
	engineAN "speedups.local/query/engines/AN"
	engineAS "speedups.local/query/engines/AS"
	engineAY "speedups.local/query/engines/AY"
	engineBD "speedups.local/query/engines/BD"
	engineBH "speedups.local/query/engines/BH"
	engineBJ "speedups.local/query/engines/BJ"
	engineBO "speedups.local/query/engines/BO"
	engineBP "speedups.local/query/engines/BP"
	engineBQ "speedups.local/query/engines/BQ"
	engineBT "speedups.local/query/engines/BT"
	engineBU "speedups.local/query/engines/BU"
	engineBW "speedups.local/query/engines/BW"
	engineBY "speedups.local/query/engines/BY"
	engineCI "speedups.local/query/engines/CI"
	engineCJ "speedups.local/query/engines/CJ"
	engineCO "speedups.local/query/engines/CO"
	engineCR "speedups.local/query/engines/CR"
	engineD "speedups.local/query/engines/D"
	engineG "speedups.local/query/engines/G"
	engineR "speedups.local/query/engines/R"
	engineV "speedups.local/query/engines/V"
)

var exact = map[string]complete{
	"D":  engineD.Solve,
	"G":  engineG.Solve,
	"R":  engineR.Solve,
	"V":  engineV.Solve,
	"AA": engineAA.Solve,
	"AE": engineAE.Solve,
	"AM": engineAM.Solve,
	"AN": engineAN.Solve,
	"AS": engineAS.Solve,
	"AY": engineAY.Solve,
	"BD": engineBD.Solve,
	"BH": engineBH.Solve,
}

var fast = map[string]checked{
	"BJ": engineBJ.Try,
	"BO": engineBO.Try,
	"BP": engineBP.Try,
	"BQ": engineBQ.Try,
	"BT": engineBT.Try,
	"BU": engineBU.Try,
	"BW": engineBW.Try,
	"BY": engineBY.Try,
	"CI": engineCI.Try,
	"CJ": engineCJ.Try,
	"CO": engineCO.Try,
	"CR": engineCR.Try,
}
