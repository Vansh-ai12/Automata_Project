"""Command-line interface for the DFA simulator."""
from __future__ import annotations

from dfa import DFA, DFAError, InvalidSymbolError


def run_string(dfa: DFA, text: str, verbose: bool = True) -> bool:
    shown = text if text else "ε (empty string)"
    try:
        result = dfa.trace(text)
    except InvalidSymbolError as e:
        print(f"  Error: {e}")
        return False
    if verbose:
        print(f"\nInput: {shown}")
        print(f"  start: {dfa.start}")
        for s in result.steps:
            nxt = s.next_state if s.next_state is not None else "∅ (no transition → dead state)"
            print(f"  [{s.index + 1}] {s.state} --{s.symbol}--> {nxt}")
    verdict = "ACCEPTED ✔" if result.accepted else "REJECTED ✘"
    print(f"  Result: {verdict}  (ended in {result.final_state or 'dead state'})")
    return result.accepted


def interactive(dfa: DFA) -> None:
    print(f"\nLoaded: {dfa.name}")
    print(dfa.table_text())
    print("\nType a string and press Enter (empty line = empty string, 'q' to quit).")
    while True:
        try:
            text = input("\nstring> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.lower() == "q":
            break
        run_string(dfa, text)


def run_cli(path: str, strings: list[str]) -> int:
    try:
        dfa = DFA.from_file(path)
    except (DFAError, OSError) as e:
        print(f"Could not load DFA: {e}")
        return 1
    if strings:
        print(f"DFA: {dfa.name}\n{dfa.table_text()}")
        for s in strings:
            run_string(dfa, s)
    else:
        interactive(dfa)
    return 0
