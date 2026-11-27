"""Tkinter GUI: draws the DFA as a state diagram and animates a run."""
from __future__ import annotations

import math
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, Optional, Tuple

from dfa import DFA, DFAError, InvalidSymbolError

EXAMPLES_DIR = Path(__file__).parent / "examples"
RADIUS = 28
COL_BG, COL_NODE, COL_ACTIVE = "#ffffff", "#f4f6fb", "#ffe27a"
COL_OK, COL_BAD, COL_EDGE = "#8fdc9a", "#f19c9c", "#444444"

Point = Tuple[float, float]


def _norm(dx: float, dy: float) -> Point:
    d = math.hypot(dx, dy) or 1.0
    return dx / d, dy / d


def _rot(v: Point, deg: float) -> Point:
    a = math.radians(deg)
    return v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("DFA Simulator")
        self.geometry("1100x680")
        self.minsize(800, 520)

        self.dfa: Optional[DFA] = None
        self.result = None
        self.pos = 0
        self.current: Optional[str] = None
        self.started = False
        self.done = False
        self.accepted = False
        self.after_id = None
        self.positions: Dict[str, Point] = {}

        self._build_ui()
        examples = sorted(EXAMPLES_DIR.glob("*.json"))
        if examples:
            self.load_file(examples[0])
            self.example_var.set(examples[0].stem)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Button(top, text="Open DFA (.json)…", command=self.open_dialog).pack(side="left")
        ttk.Label(top, text="  Examples:").pack(side="left")
        self.example_var = tk.StringVar()
        names = [p.stem for p in sorted(EXAMPLES_DIR.glob("*.json"))]
        box = ttk.Combobox(top, textvariable=self.example_var, values=names,
                           state="readonly", width=24)
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>",
                 lambda _e: self.load_file(EXAMPLES_DIR / f"{self.example_var.get()}.json"))
        self.name_label = ttk.Label(top, text="", font=("Segoe UI", 10, "bold"))
        self.name_label.pack(side="left", padx=14)

        inp = ttk.Frame(self, padding=(8, 0, 8, 8))
        inp.pack(fill="x")
        ttk.Label(inp, text="Input string:").pack(side="left")
        self.input_var = tk.StringVar()
        entry = ttk.Entry(inp, textvariable=self.input_var, width=30, font=("Consolas", 12))
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda _e: self.run_animated())
        entry.bind("<Key>", lambda _e: self.after_idle(self._input_changed))
        for text, cmd in (("Step ▶", self.step), ("Run ⏵⏵", self.run_animated),
                          ("Instant ⚡", self.run_instant), ("Reset ↺", self.reset)):
            ttk.Button(inp, text=text, command=cmd).pack(side="left", padx=3)
        ttk.Label(inp, text="  Speed:").pack(side="left")
        self.speed = tk.IntVar(value=700)
        ttk.Scale(inp, from_=150, to=1500, variable=self.speed, length=110).pack(side="left")
        ttk.Label(inp, text="(slow ← →)", foreground="#777").pack(side="left")

        self.status = tk.StringVar(value="Load a DFA and enter a string.")
        ttk.Label(self, textvariable=self.status, padding=(10, 0, 10, 6),
                  font=("Segoe UI", 11, "bold")).pack(fill="x")

        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.canvas = tk.Canvas(body, bg=COL_BG, highlightthickness=1,
                                highlightbackground="#bbb")
        self.canvas.bind("<Configure>", lambda _e: self.draw())
        body.add(self.canvas, weight=4)

        side = ttk.Frame(body)
        body.add(side, weight=2)
        ttk.Label(side, text="Transition table  (-> start, * accepting)").pack(anchor="w")
        self.table = tk.Text(side, height=10, width=36, font=("Consolas", 10),
                             state="disabled", wrap="none", bg="#fafafa", fg="#111111")
        self.table.pack(fill="x")
        ttk.Label(side, text="Trace").pack(anchor="w", pady=(8, 0))
        frame = ttk.Frame(side)
        frame.pack(fill="both", expand=True)
        self.trace_box = tk.Text(frame, width=36, font=("Consolas", 10),
                                 state="disabled", bg="#fafafa", fg="#111111")
        sb = ttk.Scrollbar(frame, command=self.trace_box.yview)
        self.trace_box.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.trace_box.pack(side="left", fill="both", expand=True)

    # -------------------------------------------------------------- loading
    def open_dialog(self) -> None:
        path = filedialog.askopenfilename(
            title="Open DFA definition", initialdir=EXAMPLES_DIR,
            filetypes=[("DFA JSON", "*.json"), ("All files", "*.*")])
        if path:
            self.load_file(Path(path))

    def load_file(self, path: Path) -> None:
        try:
            self.dfa = DFA.from_file(path)
        except (DFAError, OSError) as e:
            messagebox.showerror("Could not load DFA", str(e))
            return
        self.name_label.config(text=self.dfa.name)
        self._set_text(self.table, self.dfa.table_text())
        self.reset()

    # ----------------------------------------------------------- simulation
    def _input_changed(self) -> None:
        if self.started:
            self.reset()

    def reset(self) -> None:
        self._cancel_timer()
        self.started = self.done = self.accepted = False
        self.result, self.pos = None, 0
        self.current = self.dfa.start if self.dfa else None
        self._set_text(self.trace_box, "")
        self.status.set("Ready. Enter a string and press Step or Run.")
        self.draw()

    def _begin(self) -> bool:
        if not self.dfa:
            messagebox.showinfo("No DFA", "Load a DFA first.")
            return False
        try:
            self.result = self.dfa.trace(self.input_var.get().strip())
        except InvalidSymbolError as e:
            messagebox.showerror("Invalid input", str(e))
            return False
        self.started, self.done, self.pos = True, False, 0
        self.current = self.dfa.start
        self._set_text(self.trace_box, f"start: {self.dfa.start}\n")
        self.status.set(f"Start in {self.dfa.start}")
        self.draw()
        if not self.result.steps:       # empty string
            self._finish()
        return True

    def step(self) -> None:
        if self.done:
            return
        if not self.started and not self._begin():
            return
        if self.done:
            return
        s = self.result.steps[self.pos]
        self.pos += 1
        self.current = s.next_state
        nxt = s.next_state if s.next_state is not None else "∅ (dead)"
        self._append(f"[{s.index + 1}] {s.state} --{s.symbol}--> {nxt}\n")
        self.status.set(f"Read '{s.symbol}':  {s.state} → {nxt}")
        self.draw(highlight_edge=(s.state, s.next_state, s.symbol))
        if self.pos >= len(self.result.steps) or s.next_state is None:
            self._finish()

    def _finish(self) -> None:
        self.done = True
        self.accepted = self.result.accepted
        verdict = "ACCEPTED ✔" if self.accepted else "REJECTED ✘"
        end = self.result.final_state or "dead state"
        self._append(f"\n{verdict}  (ended in {end})\n")
        self.status.set(f"{verdict} — ended in {end}")
        self.draw()

    def run_animated(self) -> None:
        self._cancel_timer()
        if self.done or not self.started:
            if not self._begin():
                return
        self._tick()

    def _tick(self) -> None:
        if self.done:
            return
        self.step()
        if not self.done:
            delay = 1650 - int(self.speed.get())      # right of slider = faster
            self.after_id = self.after(delay, self._tick)

    def run_instant(self) -> None:
        self._cancel_timer()
        if not self._begin():
            return
        while not self.done:
            self.step()

    def _cancel_timer(self) -> None:
        if self.after_id is not None:
            self.after_cancel(self.after_id)
            self.after_id = None

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _set_text(widget: tk.Text, text: str) -> None:
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.config(state="disabled")

    def _append(self, text: str) -> None:
        self.trace_box.config(state="normal")
        self.trace_box.insert("end", text)
        self.trace_box.see("end")
        self.trace_box.config(state="disabled")

    # -------------------------------------------------------------- drawing
    def _layout(self) -> None:
        w, h = max(self.canvas.winfo_width(), 300), max(self.canvas.winfo_height(), 300)
        cx, cy = w / 2, h / 2
        n = len(self.dfa.states)
        R = max(0.0, min(w, h) / 2 - RADIUS - 60)
        self.center = (cx, cy)
        self.positions = {}
        for i, s in enumerate(self.dfa.states):
            if n == 1:
                self.positions[s] = (cx, cy)
            else:
                ang = -math.pi / 2 + 2 * math.pi * i / n
                self.positions[s] = (cx + R * math.cos(ang), cy + R * math.sin(ang))

    def draw(self, highlight_edge=None) -> None:
        c = self.canvas
        c.delete("all")
        if not self.dfa:
            return
        self._layout()

        # group parallel transitions: (src, dst) -> [symbols]
        groups: Dict[Tuple[str, str], list] = {}
        for src in self.dfa.states:
            for sym in self.dfa.alphabet:
                dst = self.dfa.delta(src, sym)
                if dst is not None:
                    groups.setdefault((src, dst), []).append(sym)

        for (src, dst), syms in groups.items():
            hot = bool(highlight_edge and highlight_edge[0] == src and
                       highlight_edge[1] == dst and highlight_edge[2] in syms)
            self._draw_edge(src, dst, ",".join(syms), (dst, src) in groups, hot)

        # start arrow
        sx, sy = self.positions[self.dfa.start]
        c.create_line(sx - RADIUS - 45, sy, sx - RADIUS, sy, arrow="last",
                      width=2, fill=COL_EDGE)

        for s in self.dfa.states:
            x, y = self.positions[s]
            fill = COL_NODE
            if s == self.current:
                fill = COL_ACTIVE
                if self.done:
                    fill = COL_OK if self.accepted else COL_BAD
            c.create_oval(x - RADIUS, y - RADIUS, x + RADIUS, y + RADIUS,
                          fill=fill, outline="#222", width=2)
            if s in self.dfa.accepting:
                r = RADIUS - 5
                c.create_oval(x - r, y - r, x + r, y + r, outline="#222", width=2)
            c.create_text(x, y, text=s, font=("Segoe UI", 11, "bold"), fill="#111111")

        if self.started and self.current is None:
            c.create_text(self.center[0], 18, fill="#b00020",
                          text="No transition: machine fell into the dead state",
                          font=("Segoe UI", 11, "bold"))

    def _draw_edge(self, src: str, dst: str, label: str, has_reverse: bool, hot: bool) -> None:
        c = self.canvas
        color = "#d4380d" if hot else COL_EDGE
        width = 3 if hot else 2
        p1, p2 = self.positions[src], self.positions[dst]

        if src == dst:                                    # self-loop
            o = (0.0, -1.0) if len(self.dfa.states) == 1 else _norm(p1[0] - self.center[0],
                                                                      p1[1] - self.center[1])
            L = RADIUS + 42
            pts = []
            for ang, rad in ((-32, RADIUS), (-22, L), (22, L), (32, RADIUS)):
                v = _rot(o, ang)
                pts += [p1[0] + v[0] * rad, p1[1] + v[1] * rad]
            c.create_line(*pts, smooth=True, arrow="last", width=width, fill=color)
            c.create_text(p1[0] + o[0] * (L + 12), p1[1] + o[1] * (L + 12), text=label,
                          font=("Consolas", 11, "bold"), fill=color)
            return

        ux, uy = _norm(p2[0] - p1[0], p2[1] - p1[1])
        nx, ny = -uy, ux
        bend = 38 if has_reverse else 0
        mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
        ctrl = (mid[0] + nx * bend * 2, mid[1] + ny * bend * 2)
        d1 = _norm(ctrl[0] - p1[0], ctrl[1] - p1[1])
        d2 = _norm(ctrl[0] - p2[0], ctrl[1] - p2[1])
        a = (p1[0] + d1[0] * RADIUS, p1[1] + d1[1] * RADIUS)
        b = (p2[0] + d2[0] * RADIUS, p2[1] + d2[1] * RADIUS)
        if bend:
            c.create_line(*a, *ctrl, *b, smooth=True, arrow="last", width=width, fill=color)
            lx = 0.25 * a[0] + 0.5 * ctrl[0] + 0.25 * b[0]
            ly = 0.25 * a[1] + 0.5 * ctrl[1] + 0.25 * b[1]
            side = 12 if bend > 0 else -12
        else:
            c.create_line(*a, *b, arrow="last", width=width, fill=color)
            lx, ly, side = mid[0], mid[1], 12
        c.create_text(lx + nx * side, ly + ny * side, text=label,
                      font=("Consolas", 11, "bold"), fill=color)


def run_gui() -> None:
    App().mainloop()
