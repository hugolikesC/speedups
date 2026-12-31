package main

import (
	baseline "speedups.local/ranges/engines/R"
	expertAA "speedups.local/ranges/experts/AA"
	expertAE "speedups.local/ranges/experts/AE"
	expertAM "speedups.local/ranges/experts/AM"
	expertAN "speedups.local/ranges/experts/AN"
	expertAS "speedups.local/ranges/experts/AS"
	expertAY "speedups.local/ranges/experts/AY"
	expertBD "speedups.local/ranges/experts/BD"
	expertBH "speedups.local/ranges/experts/BH"
	expertBJ "speedups.local/ranges/experts/BJ"
	expertBO "speedups.local/ranges/experts/BO"
	expertBP "speedups.local/ranges/experts/BP"
	expertBQ "speedups.local/ranges/experts/BQ"
	expertBT "speedups.local/ranges/experts/BT"
	expertBU "speedups.local/ranges/experts/BU"
	expertBW "speedups.local/ranges/experts/BW"
	expertBY "speedups.local/ranges/experts/BY"
	expertCI "speedups.local/ranges/experts/CI"
	expertCJ "speedups.local/ranges/experts/CJ"
	expertCO "speedups.local/ranges/experts/CO"
	expertCR "speedups.local/ranges/experts/CR"
	expertD "speedups.local/ranges/experts/D"
	expertG "speedups.local/ranges/experts/G"
	expertR "speedups.local/ranges/experts/R"
	expertV "speedups.local/ranges/experts/V"
)

var full = baseline.Solve

var experts = map[string]specialist{
	"D":  expertD.Solve,
	"G":  expertG.Solve,
	"R":  expertR.Solve,
	"V":  expertV.Solve,
	"AA": expertAA.Solve,
	"AE": expertAE.Solve,
	"AM": expertAM.Solve,
	"AN": expertAN.Solve,
	"AS": expertAS.Solve,
	"AY": expertAY.Solve,
	"BD": expertBD.Solve,
	"BH": expertBH.Solve,
	"BJ": expertBJ.Solve,
	"BO": expertBO.Solve,
	"BP": expertBP.Solve,
	"BQ": expertBQ.Solve,
	"BT": expertBT.Solve,
	"BU": expertBU.Solve,
	"BW": expertBW.Solve,
	"BY": expertBY.Solve,
	"CI": expertCI.Solve,
	"CJ": expertCJ.Solve,
	"CO": expertCO.Solve,
	"CR": expertCR.Solve,
}
