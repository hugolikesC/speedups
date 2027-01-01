// Read the same packet as the general command. The question is known
// beforehand and its identifier is provided as a separate argument.
package main

import (
	"encoding/json"
	"fmt"
	"math/big"
	"os"
)

func main() {
	if len(os.Args) != 3 {
		panic("need question and data file")
	}
	raw, err := os.ReadFile(os.Args[2])
	if err != nil {
		panic(err)
	}
	var fields [3]json.RawMessage
	var p map[string]int64
	if json.Unmarshal(raw, &fields) != nil || json.Unmarshal(fields[2], &p) != nil {
		panic("input")
	}
	fmt.Println(experts[os.Args[1]](p))
}

var experts = map[string]func(map[string]int64) *big.Int{
	"D":  expertD,
	"G":  expertG,
	"R":  expertR,
	"V":  expertV,
	"AA": expertAA,
	"AE": expertAE,
	"AM": expertAM,
	"AN": expertAN,
	"AS": expertAS,
	"AY": expertAY,
	"BD": expertBD,
	"BH": expertBH,
	"BJ": expertBJ,
	"BO": expertBO,
	"BP": expertBP,
	"BQ": expertBQ,
	"BT": expertBT,
	"BU": expertBU,
	"BW": expertBW,
	"BY": expertBY,
	"CI": expertCI,
	"CJ": expertCJ,
	"CO": expertCO,
	"CR": expertCR,
}
