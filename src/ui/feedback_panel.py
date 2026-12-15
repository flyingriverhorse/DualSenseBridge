"""Game-specific feedback controls shared by the profile editor and Dynamic triggers."""

from dataclasses import replace
import tkinter as tk
from tkinter import ttk

from src.games.feedback import BUTTONS, DEFAULT_BINDING, Feedback, button_mask


class BindingDialog(tk.Toplevel):
    """Edit a button or two-button combination without changing the controller mapping."""

    def __init__(self, parent, index):
        super().__init__(parent)
        self.panel, self.index = parent, index
        self.title("Add button" if index is None else "Edit button")
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.bind("<Escape>", lambda _: self.destroy())
        self.bind("<Return>", lambda _: self.save())
        name, press, hold = DEFAULT_BINDING if index is None else parent.settings.bindings[index]
        first, _, extra = name.partition("+")
        self.button = tk.StringVar(self, first)
        self.extra = tk.StringVar(self, extra or "None")
        self.press, self.hold = tk.StringVar(self, press), tk.StringVar(self, hold)
        self.keep = tk.BooleanVar(self, index is not None and name in parent.settings.keep_after_release)
        self.error = tk.StringVar(self)
        form = ttk.Frame(self, padding=14)
        form.pack(fill="both", expand=True)
        for row, (label, var, choices) in enumerate((
            ("Xbox button", self.button, list(BUTTONS)),
            ("Second button", self.extra, ["None", *BUTTONS]),
            ("On press", self.press, parent.presets),
            ("On hold", self.hold, parent.presets),
        )):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=4)
            ttk.Combobox(form, values=choices, textvariable=var, state="readonly",
                         width=23).grid(row=row, column=1, sticky="ew")
        ttk.Label(form, text="A pair takes priority over a single button. Hold for 0.38 s to apply the second "
                             "effect. Choose the same preset twice for a single effect.",
                  wraplength=320, justify="left").grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Checkbutton(form, text="Keep preset after release", variable=self.keep).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Label(form, text="Use for a fixed item slot. The preset stays until you select another slot, "
                             "a visual match takes over or the game loses focus.",
                  wraplength=320, justify="left").grid(row=6, column=0, columnspan=2, sticky="w")
        ttk.Label(form, textvariable=self.error, foreground="#b03030", wraplength=320).grid(
            row=7, column=0, columnspan=2, sticky="w", pady=4)
        self.save_button = ttk.Button(form, text="Save button", command=self.save)
        self.save_button.grid(row=8, column=1, sticky="e")
        ttk.Button(form, text="Cancel", command=self.destroy).grid(row=8, column=0, sticky="w")
        owner = parent.winfo_toplevel()
        self.geometry(f"+{owner.winfo_rootx() + 40}+{owner.winfo_rooty() + 70}")
        self.grab_set()
        self.focus_set()

    def save(self):
        """Keep both orders of the same button pair from producing competing rules."""
        name = self.button.get()
        if self.extra.get() != "None":
            name += "+" + self.extra.get()
        rows = list(self.panel.settings.bindings)
        try:
            mask = button_mask(name)
        except ValueError as exc:
            self.error.set(str(exc))
            return
        if any(i != self.index and button_mask(old[0]) == mask for i, old in enumerate(rows)):
            self.error.set("This button is already assigned. Edit its existing row.")
            return
        rule = (name, self.press.get(), self.hold.get())
        kept = set(self.panel.settings.keep_after_release)
        if self.index is None:
            rows.append(rule)
        else:
            kept.discard(rows[self.index][0])
            rows[self.index] = rule
        if self.keep.get():
            kept.add(name)
        self.panel.save_rows(rows, kept, self.index if self.index is not None else len(rows) - 1)
        self.destroy()


class FeedbackPanel(ttk.Frame):
    """Edit independent sources for the selected executable. The master switch is separate."""

    def __init__(self, parent, presets, change, open_icons, configure_visual):
        super().__init__(parent, padding=10)
        self.presets = sorted(presets)
        self.change = change
        self.controller, self.block_lt = tk.BooleanVar(self), tk.BooleanVar(self)
        self.driving, self.hud = tk.BooleanVar(self), tk.BooleanVar(self)
        self.drive_preset, self.summary = tk.StringVar(self), tk.StringVar(self)
        self.settings = Feedback()

        self.radial, self.equipment = tk.BooleanVar(self), tk.BooleanVar(self)
        self.pedal = tk.BooleanVar(self)
        self.buttons = ttk.Frame(parent, padding=10)
        ttk.Label(self.buttons, text="Optional rules for mapped inputs. Visual detection works without these rules.",
                  wraplength=440, justify="left").pack(anchor="w", pady=(0, 8))
        buttons = ttk.LabelFrame(self.buttons, text="Button effects", padding=8)
        buttons.pack(fill="x")
        row = ttk.Frame(buttons)
        row.pack(fill="x")
        self.controller_check = ttk.Checkbutton(row, text="Controller input", variable=self.controller,
                                                command=self.update_options)
        self.controller_check.pack(side="left")
        self.block_check = ttk.Checkbutton(row, text="Pause other buttons while LT is down",
                                           variable=self.block_lt, command=self.update_options)
        self.block_check.pack(side="right")
        row = ttk.Frame(buttons)
        row.pack(fill="x", pady=(6, 4))
        tools = ttk.Frame(row)
        tools.pack(side="right", padx=(6, 0))
        self.add_button = ttk.Button(tools, text="Add…", width=9, command=self.edit_binding)
        self.edit_button = ttk.Button(tools, text="Edit…", width=9, command=self.edit_selected)
        self.remove_button = ttk.Button(tools, text="Remove", width=9, command=self.remove)
        for button in (self.add_button, self.edit_button, self.remove_button):
            button.pack(fill="x", pady=1)
        self.rules = ttk.Treeview(row, columns=("buttons", "press", "hold", "keep"), show="headings",
                                  height=7, selectmode="browse")
        for key, title, size in (("buttons", "Xbox input", 94), ("press", "On press", 110),
                                  ("hold", "Hold 0.38 s", 110), ("keep", "Keep", 42)):
            self.rules.heading(key, text=title, anchor="w")
            self.rules.column(key, width=size, minwidth=min(size, 70))
        scroll = ttk.Scrollbar(row, command=self.rules.yview)
        scroll.pack(side="right", fill="y")
        self.rules.configure(yscrollcommand=scroll.set)
        self.rules.pack(fill="both", expand=True)
        self.rules.bind("<Double-1>", lambda _: self.edit_selected())
        ttk.Label(buttons, text="Uses mapped Xbox buttons. X is Square by default.").pack(anchor="w")

        ttk.Label(self, text="Choose what the app should recognize. You can combine sources for each game.",
                  wraplength=440, justify="left").pack(anchor="w", pady=(0, 8))
        screen = ttk.LabelFrame(self, text="Game window", padding=10)
        screen.pack(fill="x")
        screen.columnconfigure(0, weight=1)
        self.hud_check = ttk.Checkbutton(screen, text="HUD icons", variable=self.hud, command=self.update_options)
        self.hud_check.grid(row=0, column=0, sticky="w")
        self.regions_button = ttk.Button(screen, command=lambda: configure_visual("hud"))
        self.regions_button.grid(row=0, column=1, sticky="ew", padx=(0, 4))
        self.icons_button = ttk.Button(screen, text="Teach icons…", command=open_icons)
        self.icons_button.grid(row=0, column=2, sticky="ew")
        self.radial_check = ttk.Checkbutton(screen, text="Radial menu", variable=self.radial,
                                            command=self.update_options)
        self.radial_check.grid(row=1, column=0, sticky="w", pady=(10, 0))
        self.radial_button = ttk.Button(screen, text="Set up selection wheel…",
                                        command=lambda: configure_visual("radial"))
        self.radial_button.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(10, 0))
        self.wheel_hint = ttk.Label(screen, foreground="#555", wraplength=418)
        self.wheel_hint.grid(row=2, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.equipment_check = ttk.Checkbutton(screen, text="First-person view", variable=self.equipment,
                                               command=self.update_options)
        self.equipment_check.grid(row=3, column=0, sticky="w", pady=(10, 0))
        self.equipment_button = ttk.Button(screen, text="Teach a view…",
                                           command=lambda: configure_visual("equipment"))
        self.equipment_button.grid(row=3, column=1, columnspan=2, sticky="ew", pady=(10, 0))
        self.view_hint = ttk.Label(screen, foreground="#555", wraplength=418)
        self.view_hint.grid(row=4, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.driving_check = ttk.Checkbutton(screen, text="Driving detection", variable=self.driving,
                                             command=self.update_options)
        self.driving_check.grid(row=5, column=0, sticky="w", pady=(10, 0))
        self.drive_combo = ttk.Combobox(screen, values=self.presets, textvariable=self.drive_preset,
                                        state="readonly", width=19)
        self.drive_combo.grid(row=5, column=1, columnspan=2, sticky="ew", pady=(10, 0))
        self.drive_combo.bind("<<ComboboxSelected>>", lambda _: self.update_options())
        self.pedal_check = ttk.Checkbutton(screen, text="Start checking only when L2 or R2 is pressed",
                                           variable=self.pedal, command=self.update_options)
        self.pedal_check.grid(row=6, column=0, columnspan=3, sticky="w", pady=(4, 0))
        ttk.Label(self, textvariable=self.summary, justify="left", wraplength=430,
                  foreground="#245995").pack(anchor="w", pady=(8, 4))
        row = ttk.Frame(self)
        row.pack(fill="x", pady=(4, 0))
        ttk.Label(row, text="Changes are saved for this game.").pack(side="left")
        self.defaults_button = ttk.Button(row, text="Restore game defaults", command=self.restore)
        self.defaults_button.pack(side="right")
        self.load(None)

    def load(self, pack):
        """Refresh controls without activating capture or writing to disk."""
        self.settings = settings = pack.feedback if pack else Feedback()
        self.defaults = pack.defaults if pack else Feedback()
        self.controller.set(settings.controller)
        self.block_lt.set(settings.block_lt)
        self.driving.set(settings.driving)
        self.pedal.set(settings.drive_requires_pedal)
        wheel, view = settings.radial, settings.equipment
        self.radial.set(wheel.enabled)
        self.equipment.set(view.enabled)
        self.wheel_hint.configure(text=(f"{len(wheel.slots)} slots · " +
                                        ("Confirm from a second source" if wheel.require_match else "Apply on close"))
                                  if wheel.configured else "Recognize the highlighted slot when a wheel closes.")
        self.view_hint.configure(text=(f"{len(view.samples)} saved examples" +
                                      (f" · {view.model}" if view.model else ""))
                                 if view.configured else "Recognize a visible item in a game without an icon.")
        self.drive_preset.set(settings.drive_preset)
        self.hud.set(bool(pack and pack.uses_icons))
        self.rules.delete(*self.rules.get_children())
        for i, binding in enumerate(settings.bindings):
            kept = "Yes" if binding[0] in settings.keep_after_release else "No"
            self.rules.insert("", "end", iid=str(i), values=(*binding, kept))
        if settings.bindings:
            self.rules.selection_set("0")
        for widget in (self.controller_check, self.driving_check, self.icons_button, self.defaults_button,
                       self.radial_button, self.equipment_button):
            widget.state(["!disabled" if pack else "disabled"])
        icons = bool(pack and (pack.items or pack.hud))
        self.hud_check.state(["!disabled" if icons else "disabled"])
        self.regions_button.state(["!disabled" if icons else "disabled"])
        self.regions_button.configure(text=f"Areas ({len(pack.hud_areas) if pack else 0})…")
        self.radial_check.state(["!disabled" if wheel.configured else "disabled"])
        self.equipment_check.state(["!disabled" if view.configured else "disabled"])
        self.pedal_check.state(["!disabled" if settings.driving else "disabled"])
        self.drive_combo.configure(state="readonly" if settings.driving else "disabled")
        for widget in (self.add_button, self.edit_button, self.remove_button, self.block_check):
            widget.state(["!disabled" if settings.controller else "disabled"])
        if settings.driving:
            summary = ("Driving checks chase view on pedal input and while coasting." if settings.drive_requires_pedal
                       else "Driving checks chase view automatically, even without pedal input.")
        elif self.hud.get() or wheel.enabled or view.enabled:
            summary = "Only selected game areas are read. Automatic captures stay in memory."
        elif settings.controller:
            summary = "No screen capture. Only the optional button rules are active."
        else:
            summary = "No screen capture. Set up a visual source or teach a HUD icon to get started."
        self.summary.set(summary)

    def update_options(self):
        """A new controller rule works immediately with the default X press and hold pair."""
        bindings = self.settings.bindings
        if self.controller.get() and not bindings:
            bindings = (DEFAULT_BINDING,)
        self.change(replace(self.settings, controller=self.controller.get(), bindings=bindings,
                            block_lt=self.block_lt.get(), driving=self.driving.get(),
                            drive_preset=self.drive_preset.get(), drive_requires_pedal=self.pedal.get(),
                            hud=self.hud.get(), radial=replace(self.settings.radial, enabled=self.radial.get()),
                            equipment=replace(self.settings.equipment, enabled=self.equipment.get())))

    def restore(self):
        """Restore the game's sources without clearing personal icon images."""
        # Reset the switches without deleting examples the player took time to collect.
        self.change(replace(self.defaults,
                            radial=replace(self.settings.radial, enabled=self.defaults.radial.enabled),
                            equipment=replace(self.settings.equipment, enabled=self.defaults.equipment.enabled)))

    def edit_binding(self, index=None):
        return BindingDialog(self, index)

    def edit_selected(self):
        if self.controller.get() and self.rules.selection():
            self.edit_binding(int(self.rules.selection()[0]))

    def save_rows(self, rows, kept, index):
        """Save the displayed order and keep the edited row in view after reloading."""
        selected = tuple(name for name, _, _ in rows if name in kept)
        self.change(replace(self.settings, bindings=tuple(rows), keep_after_release=selected,
                            controller=bool(rows)))
        row = str(min(index, len(rows) - 1))
        if self.rules.exists(row):
            self.rules.selection_set(row)
            self.rules.see(row)

    def remove(self):
        if self.rules.selection():
            rows = list(self.settings.bindings)
            index = int(self.rules.selection()[0])
            rows.pop(index)
            self.save_rows(rows, self.settings.keep_after_release, index)
