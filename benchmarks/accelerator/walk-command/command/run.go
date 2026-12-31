// Package command reads one graph and returns all its endpoints and costs.
package command

import (
	"errors"
	"io"
	"math/big"
	"os"
	"strconv"

	parser "speedups.local/walks/readers/AE"
)

type Solver func([]int, []int64, [][2]int64) ([]int, []*big.Int)

func Run(args []string, input io.Reader, output io.Writer, solve Solver) error {
	if len(args) != 1 {
		return errors.New("expected FILE (use - for stdin)")
	}
	if args[0] != "-" {
		file, err := os.Open(args[0])
		if err != nil {
			return err
		}
		defer file.Close()
		input = file
	}
	data, err := io.ReadAll(io.LimitReader(input, (16<<20)+1))
	if err != nil {
		return err
	}
	next, cost, qs, ok := parser.Read(data)
	if !ok {
		return errors.New("expected bounded integer arrays [successors,costs,queries]")
	}
	states, sums := solve(next, cost, qs)
	if len(states) != len(qs) || len(sums) != len(qs) {
		return errors.New("incomplete calculation")
	}
	out := make([]byte, 0, 3+24*len(qs))
	out = append(out, '[')
	for i, x := range states {
		if x < 0 || x >= len(next) || sums[i] == nil {
			return errors.New("invalid result")
		}
		if i > 0 {
			out = append(out, ',')
		}
		out = append(out, '[')
		out = strconv.AppendInt(out, int64(x), 10)
		out = append(out, ',')
		out = sums[i].Append(out, 10)
		out = append(out, ']')
	}
	out = append(out, ']', '\n')
	n, err := output.Write(out)
	if err == nil && n != len(out) {
		return io.ErrShortWrite
	}
	return err
}
