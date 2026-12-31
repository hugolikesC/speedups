// Command compare runs fixed controls on their associated examples.
package main

import (
	"errors"
	"fmt"
	"os"

	"speedups.local/walks/command"
	baseline "speedups.local/walks/engines/AS"
	expertAA "speedups.local/walks/experts/AA"
	expertAE "speedups.local/walks/experts/AE"
	expertAM "speedups.local/walks/experts/AM"
	expertAN "speedups.local/walks/experts/AN"
	expertAS "speedups.local/walks/experts/AS"
	expertAY "speedups.local/walks/experts/AY"
	expertBD "speedups.local/walks/experts/BD"
	expertBH "speedups.local/walks/experts/BH"
	expertBJ "speedups.local/walks/experts/BJ"
	expertBO "speedups.local/walks/experts/BO"
	expertBP "speedups.local/walks/experts/BP"
	expertBQ "speedups.local/walks/experts/BQ"
	expertBT "speedups.local/walks/experts/BT"
	expertBU "speedups.local/walks/experts/BU"
	expertBW "speedups.local/walks/experts/BW"
	expertBY "speedups.local/walks/experts/BY"
	expertCI "speedups.local/walks/experts/CI"
	expertCJ "speedups.local/walks/experts/CJ"
	expertCO "speedups.local/walks/experts/CO"
	expertCR "speedups.local/walks/experts/CR"
	expertD "speedups.local/walks/experts/D"
	expertG "speedups.local/walks/experts/G"
	expertR "speedups.local/walks/experts/R"
	expertV "speedups.local/walks/experts/V"
)

var experts = map[string]command.Solver{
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

func run(args []string) error {
	if len(args) == 2 && args[0] == "B" {
		return command.Run(args[1:], os.Stdin, os.Stdout, baseline.Solve)
	}
	if len(args) == 3 && args[0] == "X" && experts[args[1]] != nil {
		return command.Run(args[2:], os.Stdin, os.Stdout, experts[args[1]])
	}
	return errors.New("expected B FILE or X APPLICATION FILE")
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
