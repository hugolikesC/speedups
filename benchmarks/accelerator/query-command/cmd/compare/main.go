// Command compare supplies full-precision and workload-specific controls.
package main

import (
	"errors"
	"fmt"
	"math/big"
	"os"

	"speedups.local/query/command"
	"speedups.local/query/schema"
)

type specialist struct {
	names []string
	solve func([]schema.Row, []schema.Row) *big.Int
}

// independent evaluates sum((a[0]*b[0]+c[0])*d[0]) over all quadruples.
func independent(data [][]schema.Row) *big.Int {
	sum := func(rows []schema.Row) *big.Int {
		var v int64 // at most one million entries of magnitude at most one million
		for _, r := range rows {
			v += r[0]
		}
		return big.NewInt(v)
	}
	a, b, c, d := data[0], data[1], data[2], data[3]
	ab := new(big.Int).Mul(sum(a), sum(b))
	ab.Mul(ab, big.NewInt(int64(len(c))))
	offset := sum(c)
	offset.Mul(offset, big.NewInt(int64(len(a))))
	offset.Mul(offset, big.NewInt(int64(len(b))))
	return ab.Add(ab, offset).Mul(ab, sum(d))
}

func run(args []string) error {
	if len(args) != 3 {
		return errors.New("expected B EXPR FILE or X EXAMPLE FILE")
	}
	if args[0] == "B" {
		return command.Run(args[1:], os.Stdin, os.Stdout, full)
	}
	if args[0] != "X" {
		return errors.New("unknown method")
	}
	item, ok := experts[args[1]]
	if !ok {
		return errors.New("unknown example")
	}
	f, e := os.Open(args[2])
	if e != nil {
		return e
	}
	defer f.Close()
	q := schema.Query{Names: item.names}
	rows, e := q.Read(f)
	if e != nil {
		return e
	}
	var answer *big.Int
	if item.solve == nil {
		answer = independent(rows)
	} else {
		answer = item.solve(rows[0], rows[1])
	}
	if answer == nil {
		return errors.New("missing answer")
	}
	_, e = fmt.Fprintln(os.Stdout, answer.String())
	return e
}
func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
