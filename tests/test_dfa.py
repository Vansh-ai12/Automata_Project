import sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dfa import DFA, DFAError, InvalidSymbolError  # noqa: E402


def load(name):
    return DFA.from_file(ROOT / "examples" / f"{name}.json")


class TestDFA(unittest.TestCase):
    def test_even_zeros(self):
        d = load("even_zeros")
        for s, exp in [("", True), ("1", True), ("0", False), ("00", True), ("0110", True), ("010", True), ("0100", False)]:
            self.assertEqual(d.accepts(s), exp, s)

    def test_ends_with_01(self):
        d = load("ends_with_01")
        for s, exp in [("01", True), ("1101", True), ("10", False), ("", False), ("0", False)]:
            self.assertEqual(d.accepts(s), exp, s)

    def test_divisible_by_3(self):
        d = load("divisible_by_3")
        for n in range(0, 200):
            self.assertEqual(d.accepts(bin(n)[2:]), n % 3 == 0, n)

    def test_contains_aba(self):
        d = load("contains_aba")
        for s, exp in [("aba", True), ("bbabab", True), ("abb", False), ("", False)]:
            self.assertEqual(d.accepts(s), exp, s)

    def test_partial_dead_state(self):
        d = load("partial_ab_star")
        self.assertTrue(d.accepts("abab"))
        r = d.trace("aab")
        self.assertFalse(r.accepted)
        self.assertIsNone(r.final_state)
        self.assertEqual(len(r.steps), 2)

    def test_invalid_symbol(self):
        with self.assertRaises(InvalidSymbolError):
            load("even_zeros").trace("012")

    def test_validation(self):
        with self.assertRaises(DFAError):
            DFA(["a"], ["0"], {}, "zzz", [])
        with self.assertRaises(DFAError):
            DFA(["a"], ["0"], {"a": {"0": "b"}}, "a", [])

    def test_trace_steps(self):
        r = load("even_zeros").trace("01")
        self.assertEqual([(s.state, s.symbol, s.next_state) for s in r.steps],
                         [("q0", "0", "q1"), ("q1", "1", "q1")])


if __name__ == "__main__":
    unittest.main()
