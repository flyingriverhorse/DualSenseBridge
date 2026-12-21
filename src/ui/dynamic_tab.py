"""Configure visual feedback per game and keep optional button rules separate."""

import ctypes
from dataclasses import replace
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

from PIL import Image, ImageTk

from src.games.bridge_profiles import game_folders
from src.detection.dynamic import Pack, Detector, bounds, hud_icon
from src.ui.feedback_panel import FeedbackPanel
from src.ui.calibration import pick_region
from src.windows.game_watch import foreground_exe, known_games
from src.detection.hud_capture import Monitor, capture_once, capture_status
from src.controller.output import effect_from_dict


class DynamicTab(ttk.Frame):
    SWITCH_LABEL = "Switch triggers automatically for this game in Xbox mode"
    MARKER_LABEL = "Track the wheel position automatically in Xbox mode"

    def __init__(self, parent, engine, profiles, root, auto_detect=None):
        super().__init__(parent, padding=10)
        self.engine, self.root = engine, Path(root)
        self.presets = profiles["_presets"]
        self.effects = {name: tuple(effect_from_dict(p.get(k)) for k in ("L2", "R2"))
                        for name, p in self.presets.items()}
        self.pack_data = self.crop = self.monitor = self.running = None
        self.active_pack = None
        self.auto_detect = auto_detect
        self.decision = self.last_match = None
        self.paused = False
        self.actions = ()
        self.last_input = ""
        self.last_game = self.pending = None
        self.f8_down = False
        self.enabled, self.hotkey = tk.BooleanVar(), tk.BooleanVar()
        self.choices = {}
        self.name, self.preset = tk.StringVar(), tk.StringVar(value="gun_semi")
        self.note = tk.StringVar(value="Pick a game executable to start.")
        self.live = tk.StringVar(value="No active game.")
        box = ttk.LabelFrame(self, text="Game", padding=8)
        box.pack(fill="x")
        row = ttk.Frame(box)
        row.pack(fill="x")
        self.games = ttk.Combobox(row, width=28, state="readonly")
        bundled = self.refresh_games(profiles)
        self.games.pack(side="left", fill="x", expand=True)
        self.games.bind("<<ComboboxSelected>>", lambda _: self.open_game(self.games.get()))
        ttk.Button(row, text="Browse…", command=self.browse).pack(side="left", padx=4)
        ttk.Button(row, text="Last game", command=lambda: self.open_game(self.last_game)).pack(side="left")
        self.switch = ttk.Checkbutton(box, text=self.SWITCH_LABEL, variable=self.enabled, command=self.toggle)
        self.switch.pack(anchor="w", pady=(6, 0))

        self.pages = ttk.Notebook(self)
        self.pages.pack(fill="both", expand=True, pady=(8, 4))
        icons = ttk.Frame(self.pages, padding=8)
        self.options = FeedbackPanel(self.pages, self.presets, self.change_feedback,
                                     lambda: self.pages.select(icons), self.configure_hud)
        self.pages.add(self.options, text="Automatic feedback")
        self.pages.add(icons, text="HUD icons")
        self.pages.add(self.options.buttons, text="Button rules")
        box = ttk.LabelFrame(icons, text="Learn an item", padding=8)
        box.pack(fill="x")
        self.instructions = ("Switch to the game during the countdown. On the first image, "
                             "drag around the active icon. Leave out changing text and numbers.")
        self.guide = ttk.Label(box, text=self.instructions, wraplength=410, justify="left")
        self.guide.pack(anchor="w")
        row = ttk.Frame(box)
        row.pack(fill="x", pady=6)
        self.timer = ttk.Button(row, text="Capture in 5 s", command=self.countdown)
        self.timer.pack(side="left")
        ttk.Button(row, text="Open screenshot…", command=self.open_image).pack(side="left", padx=5)
        ttk.Checkbutton(row, text="F8 in game", variable=self.hotkey).pack(side="left")
        row = ttk.Frame(box)
        row.pack(fill="x")
        self.preview = tk.Label(row, bg="#202833", fg="white", text="No icon", width=12, height=4)
        self.preview.pack(side="left", padx=(0, 8))
        fields = ttk.Frame(row)
        fields.pack(side="left", fill="x", expand=True)
        ttk.Label(fields, text="Item name").grid(row=0, column=0, sticky="w")
        self.names = ttk.Combobox(fields, textvariable=self.name, width=21)
        self.names.grid(row=0, column=1, sticky="ew", padx=5)
        self.names.bind("<<ComboboxSelected>>", self.suggest_preset)
        ttk.Label(fields, text="Preset").grid(row=1, column=0, sticky="w")
        ttk.Combobox(fields, textvariable=self.preset, values=sorted(self.presets), width=18,
                     state="readonly").grid(row=1, column=1, sticky="ew", padx=5, pady=4)
        fields.columnconfigure(1, weight=1)
        ttk.Button(fields, text="Save item", command=self.learn).grid(row=2, column=1, sticky="ew", padx=5)
        box = ttk.LabelFrame(icons, text="Saved items", padding=8)
        box.pack(fill="both", expand=True, pady=(6, 0))
        self.items = ttk.Treeview(box, columns=("name", "preset"), show="headings", height=5,
                                  selectmode="browse")
        for key in ("name", "preset"):
            self.items.heading(key, text=key.title())
            self.items.column(key, width=160)
        scroll = ttk.Scrollbar(box, command=self.items.yview)
        self.items.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.items.pack(fill="both", expand=True)
        self.items.bind("<<TreeviewSelect>>", self.select)
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(5, 0))
        ttk.Button(row, text="Remove selected", command=self.remove).pack(side="left")
        ttk.Button(row, text="Open folder", command=self.folder).pack(side="right")
        ttk.Label(self, textvariable=self.note, wraplength=460, justify="left",
                  foreground="#245995").pack(anchor="w", pady=(4, 0))
        ttk.Label(self, textvariable=self.live, wraplength=460, justify="left").pack(anchor="w", pady=4)
        if bundled:
            self.open_game(bundled[0])

    def refresh_games(self, profiles):
        """List every game, but only preselect a game that supports automatic activation."""
        self.sources = dict.fromkeys(known_games(profiles))
        automatic = []
        for key, path in game_folders().items():
            entry = profiles.get(key, {})
            for exe in entry.get("_exe", []):
                self.sources[exe.lower()] = path
                if entry.get("_auto_apply", True):
                    automatic.append(exe.lower())
        saved = {p.parent.name for p in self.root.glob("*.exe/profile.json")}
        self.games["values"] = sorted(saved | set(self.sources))
        return automatic

    def load(self, exe):
        pack = Pack(self.root, exe, self.sources.get(exe))
        # A saved local switch, including an explicit opt-out, always wins.
        if not pack.path.exists() and self.auto_detect and self.auto_detect(exe):
            pack.enabled = pack.can_switch
        return pack

    def select_feedback(self, exes):
        """Open the first executable from the editor, keeping the others available separately."""
        self.games["values"] = sorted(set(self.games["values"]) | set(exes))
        self.open_game(exes[0])
        self.pages.select(self.options)

    def refresh_default(self):
        """Sync the unsaved switch when the user changes automatic game selection."""
        pack = self.pack_data
        if pack and not pack.path.exists() and self.auto_detect:
            pack.enabled = self.auto_detect(pack.exe) and pack.can_switch
            self.enabled.set(pack.enabled)
            self.note.set(self.feedback_note())

    def configure_hud(self):
        """Edit optional HUD locations without changing the game's automatic detectors."""
        if not self.pack_data:
            self.note.set("Choose a game first.")
            return
        from src.ui.calibration import RegionsDialog

        self.cancel()
        self.hotkey.set(False)
        return RegionsDialog(self)

    def change_feedback(self, settings):
        """Save source choices locally. Editing options alone never turns on the master switch."""
        pack = self.pack_data
        if not pack:
            return
        try:
            settings.validate_presets(self.effects)
        except ValueError as exc:
            self.options.load(pack)
            self.note.set(str(exc))
            return False
        pack.feedback = settings
        if not pack.can_switch:
            pack.enabled = False
            self.enabled.set(False)
        return self.persist(self.feedback_note())

    def feedback_note(self):
        pack = self.pack_data
        if pack.feedback.shortcuts.enabled:
            return ("Use a weapon shortcut in the foreground game to switch effects."
                    if pack.enabled else "Turn on automatic switching above to use shortcut icons.")
        if pack.feedback.radial.tracks_marker and pack.feedback.radial.icons:
            return ("Wheel icon switching enabled. Keep the game in front while selecting an item."
                    if pack.enabled else "Turn on automatic switching above to use wheel icons.")
        if pack.marker_only:
            return ("Wheel tracking is on. Check the last position here after closing the menu."
                    if pack.enabled else "Enable wheel tracking above to see the last marked position.")
        if not pack.can_switch:
            if pack.feedback.radial.enabled:
                return "The wheel pauses recognition. Enable an available item source to use it."
            return "Set up an automatic source or a button rule, then turn on switching."
        if pack.enabled:
            return "Automatic switching enabled for this game in Xbox mode."
        return "Ready. Turn on automatic switching above to use these settings."

    def suggest_preset(self, event=None):
        if self.name.get() in self.choices:
            self.preset.set(self.choices[self.name.get()])

    def browse(self):
        path = filedialog.askopenfilename(filetypes=[("Game executable", "*.exe")])
        if path:
            self.open_game(Path(path).name.lower())

    def open_game(self, exe):
        if not exe:
            self.note.set("Start the game first or use Browse.")
            return
        self.cancel()
        self.hotkey.set(False)
        self.guide.config(text=self.instructions)
        try:
            self.pack_data = self.load(exe)
            self.games.set(exe)
            self.games["values"] = sorted(set(self.games["values"]) | {exe})
            self.enabled.set(self.pack_data.enabled)
            self.refresh()
            self.note.set(self.feedback_note())
            if self.pack_data.hud:
                self.guide.config(text="Automatic HUD detection is available. Capture only to teach "
                                       "another icon. Turn HUD icons on under Automatic feedback.")
        except (OSError, ValueError, TypeError) as exc:
            self.games.set("")
            self.pack_data = None
            self.enabled.set(False)
            self.refresh()
            self.note.set(str(exc))

    def refresh(self):
        self.options.load(self.pack_data)
        marker_only = self.pack_data and self.pack_data.marker_only
        self.switch.configure(text=self.MARKER_LABEL if marker_only else self.SWITCH_LABEL)
        self.choices = self.pack_data.item_presets() if self.pack_data else {}
        self.names["values"] = sorted(self.choices)
        self.items.delete(*self.items.get_children())
        if self.pack_data:
            for i, item in enumerate(self.pack_data.items):
                self.items.insert("", "end", iid=str(i), values=(item["name"], item["preset"]))
        self.name.set("")
        self.crop = None
        self.preview.configure(image="", text="No icon", width=12, height=4)

    def folder(self):
        import os
        if self.pack_data and self.pack_data.path.exists():
            os.startfile(self.pack_data.folder)
        else:
            self.note.set("Save an item or change a feedback setting to create a local folder.")

    def show_icon(self, image):
        self.crop = image
        thumbnail = image.copy()
        thumbnail.thumbnail((88, 72))
        self.photo = ImageTk.PhotoImage(thumbnail)
        self.preview.configure(image=self.photo, width=90, height=74)

    def select(self, event):
        if self.items.selection():
            item = self.pack_data.items[int(self.items.selection()[0])]
            try:
                self.show_icon(self.pack_data.image(item))
                self.name.set(item["name"])
                self.preset.set(item["preset"])
                self.note.set("Save with the same name to update this item.")
            except (OSError, ValueError) as exc:
                self.note.set(str(exc))

    def cancel(self):
        if self.pending is not None:
            self.after_cancel(self.pending)
            self.pending = None
        self.timer.config(text="Capture in 5 s", command=self.countdown)

    def countdown(self, seconds=5, retries=100):
        if not self.pack_data:
            self.note.set("Choose a game first.")
        elif seconds:
            self.timer.config(text=f"Cancel ({seconds})", command=self.cancel)
            self.pending = self.after(1000, self.countdown, seconds - 1)
        elif (current := foreground_exe()) != self.pack_data.exe:
            if retries:
                self.note.set(capture_status(self.pack_data.exe, current))
                self.timer.config(text="Cancel", command=self.cancel)
                self.pending = self.after(250, self.countdown, 0, retries - 1)
            else:
                self.cancel()
                self.note.set(f"Could not find {self.pack_data.exe} in front. "
                              "Start the game, use Last game, or open a screenshot.")
        else:
            self.pending = None
            self.cancel()
            self.capture()

    def capture(self):
        pack = self.pack_data
        try:
            region = pack.hud_areas[0].region if pack.items or pack.hud else None
            image = capture_once(pack.exe, region)
            if region:
                self.use_crop(image)
            else:
                self.pick_area(image)
        except Exception as exc:
            self.note.set(f"Capture failed · {type(exc).__name__} · {exc}")
        self.winfo_toplevel().deiconify()
        self.winfo_toplevel().lift()

    def open_image(self):
        if not self.pack_data:
            self.note.set("Choose a game first.")
            return
        self.cancel()
        path = filedialog.askopenfilename(filetypes=[("Screenshot", "*.png *.jpg *.jpeg *.bmp")])
        if path:
            try:
                with Image.open(path) as source:
                    image = source.convert("RGB")
                if self.pack_data.items or self.pack_data.hud:
                    self.use_frame(image, self.pack_data.hud_areas[0].region)
                else:
                    self.pick_area(image)
            except (OSError, ValueError, TypeError) as exc:
                self.note.set(str(exc))

    def pick_area(self, image):
        return pick_region(self, image, "Drag around the active icon", lambda region: self.use_frame(image, region))

    def use_frame(self, image, region):
        x, y, w, h = bounds((0, 0, *image.size), region)
        if not self.pack_data.hud_areas or not (self.pack_data.hud or self.pack_data.items):
            self.pack_data.region = region
        self.use_crop(image.crop((x, y, x + w, y + h)))

    def use_crop(self, image):
        self.items.selection_remove(*self.items.selection())
        self.name.set("")
        match, score = Detector(self.pack_data).match(image)
        if self.pack_data.hud:
            image = hud_icon(image, self.pack_data.hud)
            if image is None:
                self.refresh()
                self.note.set("No clear icon in the saved HUD area. Try again with the HUD visible.")
                return
            if match:
                self.preset.set(match["preset"])
        self.show_icon(image)
        name = match["name"] if match else "No match"
        self.note.set(f"{name} ({score:.0%}) · Enter an item name and choose its preset.")

    def persist(self, message):
        try:
            self.pack_data.save()
            if self.running == self.pack_data.exe:
                self.stop()
            self.refresh()
            self.note.set(message)
            return True
        except (OSError, ValueError) as exc:
            self.open_game(self.pack_data.exe)
            self.note.set(f"Could not save · {exc}")
            return False

    def learn(self):
        if self.crop is None or not self.name.get().strip():
            self.note.set("Capture an icon and enter an item name first.")
            return
        try:
            self.pack_data.learn(self.name.get(), self.preset.get(), self.crop)
            self.persist("Saved. Capture another item or enable automatic switching above."
                         if self.pack_data.feedback.hud else "Saved. Select HUD icons under Automatic feedback to use it.")
        except (ValueError, OSError) as exc:
            self.note.set(str(exc))

    def remove(self):
        if self.items.selection():
            self.pack_data.items.pop(int(self.items.selection()[0]))
            if not self.pack_data.items and not self.pack_data.hud:
                self.pack_data.region = None
                self.pack_data.feedback = replace(self.pack_data.feedback, hud_regions=())
                if not self.pack_data.can_switch:
                    self.pack_data.enabled = False
                    self.enabled.set(False)
            self.persist("Removed." if not self.pack_data.items or self.pack_data.hud
                         else "Removed. Remove all items to select a new HUD area.")

    def toggle(self):
        if not self.pack_data or (self.enabled.get() and not self.pack_data.can_switch):
            self.enabled.set(False)
            self.note.set(self.feedback_note() if self.pack_data else "Choose a game first.")
            self.pages.select(self.options)
            return
        if self.enabled.get():
            try:
                self.pack_data.feedback.validate_presets(self.effects)
            except ValueError as exc:
                self.enabled.set(False)
                self.note.set(str(exc))
                return
        self.pack_data.enabled = self.enabled.get()
        if self.pack_data.marker_only:
            self.persist(self.feedback_note() if self.enabled.get() else "Wheel tracking off.")
        else:
            self.persist("Automatic switching enabled." if self.enabled.get() else "Automatic switching off.")

    def stop(self):
        if self.monitor:
            self.monitor.done.set()
            self.monitor = None
        self.engine.set_item(None)
        self.engine.set_actions(())
        self.actions = ()
        self.last_input = ""
        self.active_pack = None
        self.decision = self.last_match = None
        self.paused = False
        self.running = None

    def _start_game(self, exe):
        """Enable inputs without starting a screen reader unless a visual source needs it."""
        try:
            pack = self.load(exe)
            if not pack.enabled or not pack.can_switch:
                self.live.set(f"{exe} · automatic switching off")
                return
            pack.feedback.validate_presets(self.effects)
            self.actions = pack.feedback.actions(self.effects)
            if pack.needs_capture:
                self.monitor = Monitor(pack)
                if self.monitor.manager.available:
                    self.monitor.start()
            self.active_pack = pack
        except (ValueError, OSError, TypeError) as exc:
            self.live.set(f"Cannot load {exe} · {exc}")

    def tick(self, exe, xbox, pedal=False):
        self.last_game = exe
        if self.hotkey.get() and self.pack_data and self.pending is None:
            down = bool(ctypes.windll.user32.GetAsyncKeyState(0x77) & 0x8000)
            if down and not self.f8_down and foreground_exe() == self.pack_data.exe:
                self.capture()
            self.f8_down = down
        target = exe if xbox else None
        if target != self.running:
            self.stop()
            self.running = target
            if target:
                self._start_game(target)
        if not target:
            self.live.set("Waiting for a game in Xbox mode.")
        pack = self.active_pack
        if not pack:
            return
        # Keep the last match visible when the player returns to the settings window.
        self.last_input = self.engine.last_input or self.last_input
        button_note = f" · Last input: {self.last_input}" if self.last_input else ""
        # Windows can keep reporting the last game while another window is in front.
        self.paused = foreground_exe() != target
        if self.paused:
            self.decision = None
            visual_note = ""
            if self.monitor:
                self.monitor.pause()
                manager = self.monitor.manager
                visual_note = manager.last_match + manager.last_wheel + manager.warnings
            self.engine.set_actions(())
            self.engine.set_item(None)
            self.live.set(f"{target} · paused in the background{visual_note}{button_note}")
            return
        if not self.monitor:
            self.engine.set_actions(self.actions)
            self.live.set(f"{target} · Controller input · no screen capture{button_note}")
            return
        self.monitor.resume(pedal)
        decision = self.monitor.decision()
        if decision is None:
            return
        self.decision = decision
        if decision.item and not decision.idle:
            self.last_match = decision
        self.engine.set_actions(() if decision.suspend_buttons else self.actions)
        status = decision.status
        if self.actions and not decision.suspend_buttons:
            status += button_note or " · Controller input"
        self.live.set(f"{target} · {status}")
        item = decision.item
        effects = self.effects.get(item["preset"]) if item else None
        if item and effects is None:
            self.live.set(f"Unknown preset: {item['preset']}")
        self.engine.set_item(effects, idle=decision.idle)
