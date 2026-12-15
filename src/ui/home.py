"""Compact controller overview. All values come from the running session."""

import tkinter as tk
from tkinter import ttk


class Home(ttk.Frame):
    def __init__(self, parent, toggle, manage, advanced):
        super().__init__(parent, padding=12)
        navy, muted, accent = "#172b46", "#53667d", "#185abb"
        header = tk.Frame(self, bg=navy, padx=18, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="DualSense Bridge", bg=navy, fg="white",
                 font=("Segoe UI", 16, "bold")).pack(anchor="w")
        self.battery = tk.Label(header, bg=navy, fg="white", font=("Segoe UI", 10))
        self.battery.pack(side="right", pady=(6, 0))
        self.connection = tk.Label(header, text="Looking for a controller…", bg=navy,
                                   fg="#c6d6ef", font=("Segoe UI", 10))
        self.connection.pack(side="left", pady=(6, 0))

        panel = tk.Frame(self, bg="white", padx=18, pady=12)
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(1, weight=1)
        tk.Label(panel, text="Xbox mode", bg="white", fg=navy,
                 font=("Segoe UI", 11, "bold")).grid(row=0, column=0, sticky="w")
        self.xbox = tk.Button(panel, command=toggle, relief="flat", fg="white",
                              activeforeground="white", cursor="hand2", width=10,
                              font=("Segoe UI", 10, "bold"))
        self.xbox.grid(row=0, column=1, sticky="e")
        self.hint = tk.Label(panel, bg="white", fg=muted, wraplength=415, justify="left")
        self.hint.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 12))
        ttk.Separator(panel).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 7))
        self.values = {}
        for row, name in enumerate(("Game", "Detection", "Item", "Effect", "Match"), 3):
            tk.Label(panel, text=name, bg="white", fg=muted,
                     font=("Segoe UI", 10)).grid(row=row, column=0, sticky="w", pady=6, padx=(0, 32))
            label = tk.Label(panel, text="—", bg="white", fg=accent if name == "Effect" else navy,
                             wraplength=300, justify="left", font=("Segoe UI", 10, "bold"))
            label.grid(row=row, column=1, sticky="w")
            self.values[name] = label
        self.note = tk.Label(panel, bg="white", fg=muted, height=2, wraplength=415, justify="left", anchor="nw")
        self.note.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 0))

        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(12, 0))
        self.manage = tk.Button(actions, text="Manage Game Profiles", command=manage, cursor="hand2",
                                font=("Segoe UI", 10, "bold"), relief="flat", bg=accent, fg="white",
                                activebackground="#134992", activeforeground="white", pady=6, padx=12)
        self.manage.pack(side="left", fill="x", expand=True)
        self.advanced = ttk.Button(actions, text="Advanced Settings", command=advanced, padding=(12, 7))
        self.advanced.pack(side="right", padx=(8, 0))

    def controller(self, state, want):
        connected = state["connected"]
        self.connection.config(text=(f"●  {state['name']} connected · {state['mode'] or '…'}"
                                     if connected else "○  Controller disconnected"),
                               fg="#83e9bf" if connected else "#ffcf98")
        level = state["battery"] if connected else None
        charging = " · Charging" if state["charging"] == "charging" else ""
        self.battery.config(text=f"Battery {level}%{charging}" if level is not None else "")
        if want and state["xbox"]:
            text, color = "ON", "#157452"
            hint = ("Games see an Xbox 360 controller." if state["hidden"] else
                    "DualSense is still visible. Games may receive duplicate input.")
        elif want:
            text, color = "Starting…", "#965a0e"
            hint = "Starting Xbox mode." if connected else "Waiting for a controller."
        else:
            text, color = "OFF", "#54647a"
            hint = "Use native controller support or turn on Xbox mode."
        self.xbox.config(text=text, bg=color, activebackground=color)
        self.hint.config(text=hint)

    def session(self, game, detection, effect, decision=None, note=""):
        item = decision.item if decision and decision.item and not decision.idle else {}
        score = decision.match_score if decision else None
        values = {"Game": game, "Detection": detection, "Item": item.get("name", "—"),
                  "Effect": effect, "Match": f"{score:.0%}" if score is not None else "—"}
        for key, value in values.items():
            self.values[key].config(text=value)
        self.note.config(text=note)
