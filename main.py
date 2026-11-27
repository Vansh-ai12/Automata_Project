"""DFA Simulator entry point.

    python main.py                           -> opens the GUI
    python main.py examples/even_zeros.json  -> interactive command-line mode
    python main.py examples/even_zeros.json 0110 111 -> test strings from the command line
"""
from __future__ import annotations

import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="DFA Simulator")
    parser.add_argument("dfa_file", nargs="?", help="path to a DFA .json file (CLI mode)")
    parser.add_argument("strings", nargs="*", help="strings to test (CLI mode)")
    args = parser.parse_args()

    if args.dfa_file:
        from cli import run_cli
        return run_cli(args.dfa_file, args.strings)

    try:
        from gui import run_gui
    except ImportError as e:
        print(f"Tkinter is not available ({e}).\n"
              "On Ubuntu/Debian: sudo apt install python3-tk\n"
              "Or use CLI mode: python main.py examples/even_zeros.json")
        return 1
    run_gui()
    return 0


if __name__ == "__main__":
    sys.exit(main())
