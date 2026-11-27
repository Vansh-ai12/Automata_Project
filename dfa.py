"""Core DFA engine: definition, validation, loading from JSON, and simulation."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


class DFAError(Exception):
    """Raised when a DFA definition is invalid."""


class InvalidSymbolError(DFAError):
    """Raised when an input string contains a symbol outside the alphabet."""


@dataclass(frozen=True)
class Step:
    """One transition taken while reading the input."""
    index: int                 # position in the input string (0-based)
    state: str                 # state before reading the symbol
    symbol: str                # symbol read
    next_state: Optional[str]  # state after; None = no transition (dead state)


@dataclass(frozen=True)
class Result:
    steps: List[Step]
    final_state: Optional[str]
    accepted: bool


class DFA:
    def __init__(self, states, alphabet, transitions, start, accepting, name="DFA"):
        self.name = name
        self.states: List[str] = list(states)
        self.alphabet: List[str] = list(alphabet)
        self.transitions: Dict[str, Dict[str, str]] = {
            s: dict(t) for s, t in transitions.items()
        }
        self.start: str = start
        self.accepting = set(accepting)
        self.validate()

    # ---------- validation ----------
    def validate(self) -> None:
        if not self.states:
            raise DFAError("The DFA must have at least one state.")
        if len(set(self.states)) != len(self.states):
            raise DFAError("Duplicate state names found.")
        if not self.alphabet:
            raise DFAError("The alphabet must not be empty.")
        for sym in self.alphabet:
            if len(sym) != 1:
                raise DFAError(f"Alphabet symbols must be single characters, got {sym!r}.")
        if self.start not in self.states:
            raise DFAError(f"Start state {self.start!r} is not in the state list.")
        bad = self.accepting - set(self.states)
        if bad:
            raise DFAError(f"Accepting states not in state list: {sorted(bad)}")
        for src, row in self.transitions.items():
            if src not in self.states:
                raise DFAError(f"Transition from unknown state {src!r}.")
            for sym, dst in row.items():
                if sym not in self.alphabet:
                    raise DFAError(f"Transition on unknown symbol {sym!r} (from {src!r}).")
                if dst not in self.states:
                    raise DFAError(f"Transition to unknown state {dst!r} (from {src!r}).")

    def is_complete(self) -> bool:
        return all(sym in self.transitions.get(s, {}) for s in self.states for sym in self.alphabet)

    # ---------- simulation ----------
    def delta(self, state: str, symbol: str) -> Optional[str]:
        return self.transitions.get(state, {}).get(symbol)

    def trace(self, text: str) -> Result:
        """Run the DFA on `text`, recording every step.

        A missing transition sends the machine to an implicit dead state:
        the run stops and the string is rejected.
        """
        for ch in text:
            if ch not in self.alphabet:
                raise InvalidSymbolError(
                    f"Symbol {ch!r} is not in the alphabet {{{', '.join(self.alphabet)}}}."
                )
        state: Optional[str] = self.start
        steps: List[Step] = []
        for i, ch in enumerate(text):
            nxt = self.delta(state, ch)
            steps.append(Step(i, state, ch, nxt))
            state = nxt
            if state is None:
                return Result(steps, None, False)
        return Result(steps, state, state in self.accepting)

    def accepts(self, text: str) -> bool:
        return self.trace(text).accepted

    # ---------- display ----------
    def table_text(self) -> str:
        """Pretty transition table as text (-> start, * accepting)."""
        def label(s: str) -> str:
            return ("->" if s == self.start else "  ") + ("*" if s in self.accepting else " ") + s
        w0 = max(len(label(s)) for s in self.states) + 1
        w = max(4, max(len(s) for s in self.states) + 1)
        lines = [" " * w0 + "".join(f"{a:<{w}}" for a in self.alphabet)]
        lines.append("-" * len(lines[0]))
        for s in self.states:
            cells = "".join(f"{(self.delta(s, a) or '-'):<{w}}" for a in self.alphabet)
            lines.append(f"{label(s):<{w0}}{cells}")
        return "\n".join(lines)

    # ---------- (de)serialisation ----------
    @classmethod
    def from_dict(cls, data: dict) -> "DFA":
        try:
            return cls(
                states=data["states"],
                alphabet=data["alphabet"],
                transitions=data["transitions"],
                start=data["start"],
                accepting=data["accepting"],
                name=data.get("name", "DFA"),
            )
        except KeyError as e:
            raise DFAError(f"Missing field in DFA file: {e}") from None

    @classmethod
    def from_file(cls, path) -> "DFA":
        try:
            with open(Path(path), encoding="utf-8") as f:
                return cls.from_dict(json.load(f))
        except json.JSONDecodeError as e:
            raise DFAError(f"Invalid JSON: {e}") from None

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "states": self.states,
            "alphabet": self.alphabet,
            "start": self.start,
            "accepting": sorted(self.accepting),
            "transitions": self.transitions,
        }
