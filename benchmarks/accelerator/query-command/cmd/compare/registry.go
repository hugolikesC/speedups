package main

import (
	baseline "speedups.local/query/engines/AN"
	expertAA "speedups.local/query/experts/AA"
	expertAE "speedups.local/query/experts/AE"
	expertAM "speedups.local/query/experts/AM"
	expertAN "speedups.local/query/experts/AN"
	expertAS "speedups.local/query/experts/AS"
	expertAY "speedups.local/query/experts/AY"
	expertBD "speedups.local/query/experts/BD"
	expertBH "speedups.local/query/experts/BH"
	expertBJ "speedups.local/query/experts/BJ"
	expertBO "speedups.local/query/experts/BO"
	expertBP "speedups.local/query/experts/BP"
	expertBQ "speedups.local/query/experts/BQ"
	expertBT "speedups.local/query/experts/BT"
	expertBU "speedups.local/query/experts/BU"
	expertBW "speedups.local/query/experts/BW"
	expertBY "speedups.local/query/experts/BY"
	expertCI "speedups.local/query/experts/CI"
	expertCJ "speedups.local/query/experts/CJ"
	expertCO "speedups.local/query/experts/CO"
	expertCR "speedups.local/query/experts/CR"
	expertD "speedups.local/query/experts/D"
	expertG "speedups.local/query/experts/G"
	expertR "speedups.local/query/experts/R"
	expertV "speedups.local/query/experts/V"
)

var full = baseline.Solve

var experts = map[string]specialist{
	"independent": {[]string{"A", "B", "C", "D"}, nil},
	"D":           {[]string{"folders", "lengths"}, expertD.Solve},
	"G":           {[]string{"pages", "pages2"}, expertG.Solve},
	"R":           {[]string{"sections", "sections2"}, expertR.Solve},
	"V":           {[]string{"traffic", "traffic2"}, expertV.Solve},
	"AA":          {[]string{"pages", "counts"}, expertAA.Solve},
	"AE":          {[]string{"lengths", "lengths2"}, expertAE.Solve},
	"AM":          {[]string{"layout", "layout2"}, expertAM.Solve},
	"AN":          {[]string{"layout", "layout2"}, expertAN.Solve},
	"AS":          {[]string{"sections", "sections2"}, expertAS.Solve},
	"AY":          {[]string{"pages", "counts"}, expertAY.Solve},
	"BD":          {[]string{"lengths", "lengths2"}, expertBD.Solve},
	"BH":          {[]string{"pages", "pages2"}, expertBH.Solve},
	"BJ":          {[]string{"sections", "sections2"}, expertBJ.Solve},
	"BO":          {[]string{"folders", "traffic"}, expertBO.Solve},
	"BP":          {[]string{"pages", "pages2"}, expertBP.Solve},
	"BQ":          {[]string{"traffic", "traffic2"}, expertBQ.Solve},
	"BT":          {[]string{"layout", "layout2"}, expertBT.Solve},
	"BU":          {[]string{"counts", "counts2"}, expertBU.Solve},
	"BW":          {[]string{"sections", "sections2"}, expertBW.Solve},
	"BY":          {[]string{"lengths", "lengths2"}, expertBY.Solve},
	"CI":          {[]string{"sections", "sections2"}, expertCI.Solve},
	"CJ":          {[]string{"folders", "counts"}, expertCJ.Solve},
	"CO":          {[]string{"traffic", "pages"}, expertCO.Solve},
	"CR":          {[]string{"traffic", "traffic2"}, expertCR.Solve},
}
