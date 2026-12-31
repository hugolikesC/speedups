package main

import (
	baseline "speedups.local/steps/engines/AS"
	expertAA "speedups.local/steps/experts/AA"
	expertAE "speedups.local/steps/experts/AE"
	expertAM "speedups.local/steps/experts/AM"
	expertAN "speedups.local/steps/experts/AN"
	expertAS "speedups.local/steps/experts/AS"
	expertAY "speedups.local/steps/experts/AY"
	expertBD "speedups.local/steps/experts/BD"
	expertBH "speedups.local/steps/experts/BH"
	expertBJ "speedups.local/steps/experts/BJ"
	expertBO "speedups.local/steps/experts/BO"
	expertBP "speedups.local/steps/experts/BP"
	expertBQ "speedups.local/steps/experts/BQ"
	expertBT "speedups.local/steps/experts/BT"
	expertBU "speedups.local/steps/experts/BU"
	expertBW "speedups.local/steps/experts/BW"
	expertBY "speedups.local/steps/experts/BY"
	expertCI "speedups.local/steps/experts/CI"
	expertCJ "speedups.local/steps/experts/CJ"
	expertCO "speedups.local/steps/experts/CO"
	expertCR "speedups.local/steps/experts/CR"
	expertD "speedups.local/steps/experts/D"
	expertG "speedups.local/steps/experts/G"
	expertR "speedups.local/steps/experts/R"
	expertV "speedups.local/steps/experts/V"
)

var full = baseline.Advance

var experts = map[string]specialist{
	"D":  expertD.Advance,
	"G":  expertG.Advance,
	"R":  expertR.Advance,
	"V":  expertV.Advance,
	"AA": expertAA.Advance,
	"AE": expertAE.Advance,
	"AM": expertAM.Advance,
	"AN": expertAN.Advance,
	"AS": expertAS.Advance,
	"AY": expertAY.Advance,
	"BD": expertBD.Advance,
	"BH": expertBH.Advance,
	"BJ": expertBJ.Advance,
	"BO": expertBO.Advance,
	"BP": expertBP.Advance,
	"BQ": expertBQ.Advance,
	"BT": expertBT.Advance,
	"BU": expertBU.Advance,
	"BW": expertBW.Advance,
	"BY": expertBY.Advance,
	"CI": expertCI.Advance,
	"CJ": expertCJ.Advance,
	"CO": expertCO.Advance,
	"CR": expertCR.Advance,
}
