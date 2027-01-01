// Benchmark only. A caller supplies the exact application for these generated, trusted inputs.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"strconv"
)

var specialists = map[string]func(int64, []any) *big.Int{
	"D":  solveD,
	"G":  solveG,
	"R":  solveR,
	"V":  solveV,
	"AA": solveAA,
	"AE": solveAE,
	"AM": solveAM,
	"AN": solveAN,
	"AS": solveAS,
	"AY": solveAY,
	"BD": solveBD,
	"BH": solveBH,
	"BJ": solveBJ,
	"BO": solveBO,
	"BP": solveBP,
	"BQ": solveBQ,
	"BT": solveBT,
	"BU": solveBU,
	"BW": solveBW,
	"BY": solveBY,
	"CI": solveCI,
	"CJ": solveCJ,
	"CO": solveCO,
	"CR": solveCR,
}

func leaf(e []any, path ...int) string {
	var v any = e
	for _, i := range path {
		v = v.([]any)[i]
	}
	return string(v.(json.Number))
}

func num(e []any, path ...int) int64 {
	v, err := strconv.ParseInt(leaf(e, path...), 10, 64)
	if err != nil {
		panic(err)
	}
	return v
}

func whole(e []any, path ...int) *big.Int {
	v, ok := new(big.Int).SetString(leaf(e, path...), 10)
	if !ok {
		panic("expected an integer")
	}
	return v
}

func root(x int64) int64 {
	return new(big.Int).Sqrt(big.NewInt(x)).Int64()
}

func floor(a, b int64) int64 {
	q, r := a/b, a%b
	if r != 0 && (r < 0) != (b < 0) {
		q--
	}
	return q
}

func calc(team string, raw []byte) string {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var pair []any
	if err := d.Decode(&pair); err != nil {
		panic(err)
	}
	n := num(pair, 0)
	if team == "read" {
		return strconv.FormatInt(n, 10)
	}
	return specialists[team](n, pair[1].([]any)).String()
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "check" {
		sc := bufio.NewScanner(os.Stdin)
		w := bufio.NewWriter(os.Stdout)
		for sc.Scan() {
			who, b, ok := bytes.Cut(sc.Bytes(), []byte{'\t'})
			if !ok {
				panic("expected team and bytes")
			}
			fmt.Fprintln(w, calc(string(who), b))
		}
		if err := sc.Err(); err != nil {
			panic(err)
		}
		if err := w.Flush(); err != nil {
			panic(err)
		}
		return
	}
	if len(os.Args) != 3 {
		panic("expected application and file")
	}
	raw, err := os.ReadFile(os.Args[2])
	if err != nil {
		panic(err)
	}
	fmt.Println(calc(os.Args[1], raw))
}
