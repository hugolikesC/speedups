// Command first processes one integer job without persistent state.
package main

import (
	"errors"
	"fmt"
	"io"
	"os"

	tables "speedups.local/query/command"
	joinsum "speedups.local/query/solver"
	ranges "speedups.local/ranges/command"
	polynomial "speedups.local/ranges/solver"
	steps "speedups.local/steps/command"
	updates "speedups.local/steps/solver"
	walks "speedups.local/walks/command"
	paths "speedups.local/walks/engines/AA"
)

const help = `Speedups First 1.0.0

Run one exact integer calculation and exit.

  speedups-first sum 'EXPRESSION' FILE      Sum products over tables
  speedups-first ranges 'EXPRESSION' FILE   Sum polynomials over nested ranges
  speedups-first step FILE                  Apply repeating affine updates
  speedups-first walk FILE                  Follow weighted, deterministic paths

Give a JSON file or - for standard input. Expressions use a restricted
integer grammar. See the included guide for examples, limits and units.`

func run(args []string, in io.Reader, out io.Writer) error {
	if len(args) == 0 {
		return errors.New("choose sum, ranges, step or walk (see --help)")
	}
	switch args[0] {
	case "sum":
		return tables.Run(args[1:], in, out, joinsum.Solve)
	case "ranges":
		return ranges.Run(args[1:], in, out, polynomial.Solve)
	case "step":
		return steps.Run(args[1:], in, out, updates.Solve)
	case "walk":
		return walks.Run(args[1:], in, out, paths.Solve)
	case "--help", "-h", "--version":
		if len(args) != 1 {
			return errors.New("unexpected arguments")
		}
		message := help
		if args[0] == "--version" {
			message = "Speedups First 1.0.0"
		}
		_, err := fmt.Fprintln(out, message)
		return err
	default:
		return errors.New("unknown command (see --help)")
	}
}

func main() {
	if err := run(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "speedups-first:", err)
		os.Exit(1)
	}
}
