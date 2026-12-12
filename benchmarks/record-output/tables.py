"""Audit and report the JSON comparison."""
import compare
from sequence_report import main

if __name__ == "__main__":
    main(compare, ("313", "315", "310"))
