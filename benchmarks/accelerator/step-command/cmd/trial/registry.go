package main

import (
	engineAA "speedups.local/steps/engines/AA"
	engineAE "speedups.local/steps/engines/AE"
	engineAM "speedups.local/steps/engines/AM"
	engineAN "speedups.local/steps/engines/AN"
	engineAS "speedups.local/steps/engines/AS"
	engineAY "speedups.local/steps/engines/AY"
	engineBD "speedups.local/steps/engines/BD"
	engineBH "speedups.local/steps/engines/BH"
	engineBJ "speedups.local/steps/engines/BJ"
	engineBO "speedups.local/steps/engines/BO"
	engineBP "speedups.local/steps/engines/BP"
	engineBQ "speedups.local/steps/engines/BQ"
	engineBT "speedups.local/steps/engines/BT"
	engineBU "speedups.local/steps/engines/BU"
	engineBW "speedups.local/steps/engines/BW"
	engineBY "speedups.local/steps/engines/BY"
	engineCI "speedups.local/steps/engines/CI"
	engineCJ "speedups.local/steps/engines/CJ"
	engineCO "speedups.local/steps/engines/CO"
	engineCR "speedups.local/steps/engines/CR"
	engineD "speedups.local/steps/engines/D"
	engineG "speedups.local/steps/engines/G"
	engineR "speedups.local/steps/engines/R"
	engineV "speedups.local/steps/engines/V"
)

var exact = map[string]complete{
	"D":  engineD.Advance,
	"G":  engineG.Advance,
	"R":  engineR.Advance,
	"V":  engineV.Advance,
	"AA": engineAA.Advance,
	"AE": engineAE.Advance,
	"AM": engineAM.Advance,
	"AN": engineAN.Advance,
	"AS": engineAS.Advance,
	"AY": engineAY.Advance,
	"BD": engineBD.Advance,
	"BH": engineBH.Advance,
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
