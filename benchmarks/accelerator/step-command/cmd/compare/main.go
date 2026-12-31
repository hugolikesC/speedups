// Command compare runs the second general method or a fixed application.
package main

import (
	"errors"
	"fmt"
	"math/big"
	"os"

	"speedups.local/steps/command"
)

type specialist func([]int64, [][][]int64, int64) []*big.Int

func run(args []string) error {
	if len(args) == 2 && args[0] == "B" {
		return command.Run(args[1:], os.Stdin, os.Stdout, full)
	}
	if len(args) != 3 || args[0] != "X" {
		return errors.New("expected B FILE or X APPLICATION FILE")
	}
	fn := experts[args[1]]
	if fn == nil {
		return errors.New("unknown application")
	}
	return command.Run(args[2:], os.Stdin, os.Stdout, func(state []int64, steps [][][]int64, ticks int64) ([]*big.Int, bool) {
		return fn(state, steps, ticks), true
	})
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
