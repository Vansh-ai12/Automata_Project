# DFA Simulator (Python)

A Deterministic Finite Automaton simulator with a **GUI** (state diagram + step-by-step animation)
and a **command-line** mode. Standard library only — no `pip install` needed.

## Run in VS Code
1. Unzip, then **File → Open Folder…** and choose `dfa_simulator`.
2. Open `main.py` and press **▶ Run** (or F5, then pick *DFA Simulator (GUI)*).
3. Or in the terminal:
   ```
   python main.py                                   # GUI
   python main.py examples/even_zeros.json          # interactive CLI
   python main.py examples/even_zeros.json 0110 111 # test strings directly
   python -m unittest discover -s tests -v          # run tests
   ```
Requires Python 3.8+. On Linux if the GUI fails: `sudo apt install python3-tk`.

## Using the GUI
- Pick an **example** or **Open DFA (.json)**.
- Type an input string, then **Step** (one symbol at a time), **Run** (animated; adjust Speed),
  **Instant** (whole run at once) or **Reset**.
- The current state is yellow; at the end it turns **green** (accepted) or **red** (rejected).
  Double circle = accepting state, arrow from the left = start state.

## DFA file format (JSON)
```json
{
  "name": "Binary strings with an even number of 0s",
  "states": ["q0", "q1"],
  "alphabet": ["0", "1"],
  "start": "q0",
  "accepting": ["q0"],
  "transitions": {
    "q0": {"0": "q1", "1": "q0"},
    "q1": {"0": "q0", "1": "q1"}
  }
}
```
- Alphabet symbols must be single characters.
- Missing transitions are allowed: the machine falls into an implicit dead state and rejects.

## Files
| File | Purpose |
|---|---|
| `main.py` | Entry point (GUI or CLI) |
| `dfa.py` | DFA class: validation, loading, simulation |
| `gui.py` | Tkinter GUI with diagram drawing and animation |
| `cli.py` | Command-line mode |
| `examples/` | Sample DFAs (add your own `.json` here) |
| `tests/` | Unit tests |
