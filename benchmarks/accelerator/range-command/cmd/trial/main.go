// Command trial compares the arithmetic after verifying both readers.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"reflect"
	"time"

	eAA "speedups.local/ranges/engines/AA"
	eAE "speedups.local/ranges/engines/AE"
	eAM "speedups.local/ranges/engines/AM"
	eAN "speedups.local/ranges/engines/AN"
	eAS "speedups.local/ranges/engines/AS"
	eAY "speedups.local/ranges/engines/AY"
	eBD "speedups.local/ranges/engines/BD"
	eBH "speedups.local/ranges/engines/BH"
	eD "speedups.local/ranges/engines/D"
	eG "speedups.local/ranges/engines/G"
	eR "speedups.local/ranges/engines/R"
	eV "speedups.local/ranges/engines/V"
	"speedups.local/ranges/schema"
)

type exact func([][]int64, *schema.Expr) *big.Int

var solvers = map[string]exact{
	"D":  eD.Solve,
	"G":  eG.Solve,
	"R":  eR.Solve,
	"V":  eV.Solve,
	"AA": eAA.Solve,
	"AE": eAE.Solve,
	"AM": eAM.Solve,
	"AN": eAN.Solve,
	"AS": eAS.Solve,
	"AY": eAY.Solve,
	"BD": eBD.Solve,
	"BH": eBH.Solve,
}

type problem struct {
	ID     int
	Label  string
	Source string
	Params map[string]int64
	Bounds [][]int64
	Tree   *schema.Expr
	Answer string
	Order  []string
}
type reading struct {
	ID    int     `json:"id"`
	Times []int64 `json:"ns"`
}

func run(p *problem) (reading, error) {
	r := reading{ID: p.ID}
	b, e, err := schema.Parse(p.Source, p.Params)
	if err != nil {
		return r, fmt.Errorf("failed to read %s %q: %w", p.Label, p.Source, err)
	}
	if !reflect.DeepEqual(b, p.Bounds) || !reflect.DeepEqual(e, p.Tree) {
		return r, fmt.Errorf("different reader result on %s %q", p.Label, p.Source)
	}
	for _, name := range p.Order {
		fn := solvers[name]
		if fn == nil {
			return r, fmt.Errorf("missing engine %s", name)
		}
		start := time.Now()
		sum := fn(b, e)
		ns := time.Since(start).Nanoseconds()
		if sum == nil || sum.String() != p.Answer || ns < 0 {
			return r, fmt.Errorf("%s, engine %s gave %v, expected %s", p.Label, name, sum, p.Answer)
		}
		if !reflect.DeepEqual(b, p.Bounds) || !reflect.DeepEqual(e, p.Tree) {
			return r, fmt.Errorf("inputs changed by %s", name)
		}
		r.Times = append(r.Times, ns)
	}
	return r, nil
}

func runAll() error {
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 65536), 8<<20)
	encoder := json.NewEncoder(os.Stdout)
	for scanner.Scan() {
		var p problem
		if err := json.Unmarshal(scanner.Bytes(), &p); err != nil {
			return err
		}
		r, err := run(&p)
		if err != nil {
			return fmt.Errorf("job %d: %w", p.ID, err)
		}
		if err := encoder.Encode(r); err != nil {
			return err
		}
	}
	return scanner.Err()
}

func main() {
	if err := runAll(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
