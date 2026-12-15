"""Calibrate radial selection from a game screenshot and a highlight color."""

from dataclasses import replace
import math
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

from src.detection.radial import RadialDetector, SIZE
from src.games.vision import RadialMenu
from src.ui.calibration import VisualDialog, crop, pick_region


class RadialDialog(VisualDialog):
    """Map numbered clockwise sectors to presets and test the open menu without playing."""

    def __init__(self, tab):
        super().__init__(tab, "Radial menu", "Drag tightly around the whole open wheel in a screenshot. "
                         "Set the slot count and click the highlight to sample its color. Select each row to assign a preset.")
        self.config = config = self.draft.feedback.radial
        self.region = config.region
        self.reference = config.reference
        self.image = None
        self.slots = list(config.slots) or [None] * 8
        self.count = tk.IntVar(self, len(self.slots))
        self.angle = tk.StringVar(self, f"{config.first_angle:g}")
        self.color = tk.StringVar(self, config.highlight)
        self.tolerance = tk.StringVar(self, str(config.tolerance))
        self.require_match = tk.BooleanVar(self, config.require_match)
        self.preset = tk.StringVar(self)
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        ttk.Label(row, text="Slots").pack(side="left")
        count = ttk.Combobox(row, textvariable=self.count, values=list(range(2, 25)), width=3, state="readonly")
        count.pack(side="left", padx=(6, 14))
        count.bind("<<ComboboxSelected>>", self.resize)
        ttk.Label(row, text="Slot 1 angle (°)").pack(side="left")
        ttk.Entry(row, textvariable=self.angle, width=6).pack(side="left", padx=(6, 14))
        self.angle_listener = self.angle.trace_add("write", self.draw)
        ttk.Label(row, text="0° at the top, clockwise").pack(side="left")
        row = ttk.Frame(self.body)
        row.pack(fill="x", pady=8)
        self.preview = tk.Canvas(row, width=SIZE, height=SIZE, bg="#202833", cursor="crosshair", highlightthickness=0)
        self.preview.pack(side="left", padx=(0, 12))
        self.preview.bind("<Button-1>", self.sample)
        fields = ttk.Frame(row)
        fields.pack(side="left", fill="both", expand=True)
        group = ttk.Frame(fields)
        group.pack(fill="both", expand=True)
        self.rows = ttk.Treeview(group, columns=("slot", "preset"), show="headings", selectmode="browse", height=7)
        for key, width in (("slot", 54), ("preset", 165)):
            self.rows.heading(key, text=key.title())
            self.rows.column(key, width=width)
        scroll = ttk.Scrollbar(group, command=self.rows.yview)
        scroll.pack(side="right", fill="y")
        self.rows.configure(yscrollcommand=scroll.set)
        self.rows.pack(fill="both", expand=True)
        self.rows.bind("<<TreeviewSelect>>", self.select)
        picker = ttk.Combobox(fields, textvariable=self.preset, values=["Ignore", *self.presets], state="readonly")
        picker.pack(fill="x", pady=(6, 0))
        picker.bind("<<ComboboxSelected>>", self.assign)
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        ttk.Label(row, text="Highlight").pack(side="left")
        ttk.Entry(row, textvariable=self.color, width=9).pack(side="left", padx=6)
        self.swatch = tk.Label(row, width=3)
        self.swatch.pack(side="left")
        self.color_listener = self.color.trace_add("write", self.update_swatch)
        self.update_swatch()
        ttk.Label(row, text="Color tolerance").pack(side="left", padx=(14, 6))
        ttk.Entry(row, textvariable=self.tolerance, width=5).pack(side="left")
        ttk.Button(row, text="Check reference", command=self.check).pack(side="right")
        ttk.Checkbutton(self.body, text="Wait for the same preset from HUD icons or first-person view",
                        variable=self.require_match).pack(anchor="w", pady=(10, 0))
        ttk.Label(self.body, text="Leave off to apply the last stable highlight when the menu closes. "
                                  "Use confirmation if closing and cancelling look the same.", wraplength=520,
                  justify="left").pack(anchor="w")
        self.finish()
        if self.reference:
            try:
                self.image = self.draft.visual(self.reference)
            except (OSError, ValueError):
                self.status.set("Open a new screenshot to replace the missing reference.")
        self.resize()

    def destroy(self):
        """Tcl variable traces outlive their widgets and would retain every reference image."""
        self.angle.trace_remove("write", self.angle_listener)
        self.color.trace_remove("write", self.color_listener)
        super().destroy()

    def update_swatch(self, *_):
        try:
            self.swatch.configure(bg=self.color.get())
        except tk.TclError:
            self.swatch.configure(bg="#878787")

    def resize(self, event=None):
        """Keep existing assignments at the same row numbers when the slot count changes."""
        count = self.count.get()
        self.slots = (self.slots + [None] * count)[:count]
        self.rows.delete(*self.rows.get_children())
        for i, preset in enumerate(self.slots):
            self.rows.insert("", "end", iid=str(i), values=(i + 1, preset or "Ignore"))
        self.rows.selection_set("0")
        self.select()

    def select(self, event=None):
        if self.rows.selection():
            index = int(self.rows.selection()[0])
            self.preset.set(self.slots[index] or "Ignore")
            self.draw()

    def assign(self, event=None):
        if self.rows.selection():
            key = self.rows.selection()[0]
            self.slots[int(key)] = None if self.preset.get() == "Ignore" else self.preset.get()
            self.rows.set(key, "preset", self.preset.get())

    def draw(self, *_):
        """Show sector numbers on the preview only. The saved PNG never includes the overlay."""
        self.preview.delete("all")
        center = SIZE / 2
        if self.image is not None:
            self.scaled = self.image.resize((SIZE, SIZE), Image.Resampling.BOX)
            self.photo = ImageTk.PhotoImage(self.scaled, master=self)
            self.preview.create_image(center, center, image=self.photo)
        else:
            self.preview.create_text(center, center, text="Open a wheel image", fill="white")
        try:
            angle = float(self.angle.get())
        except ValueError:
            return
        if not -360 <= angle <= 360:
            return
        for i in range(len(self.slots)):
            direction = math.radians(angle + 360 * i / len(self.slots))
            x = center * (1 + .78 * math.sin(direction))
            y = center * (1 - .78 * math.cos(direction))
            selected = str(i) in self.rows.selection()
            self.preview.create_oval(x - 10, y - 10, x + 10, y + 10, fill="#1457b1" if selected else "#202833",
                                     outline="#66ffd2" if selected else "#e1e9f4", width=2 if selected else 1)
            self.preview.create_text(x, y, text=str(i + 1), fill="white")

    def sample(self, event):
        if self.image is None or not (0 <= event.x < SIZE and 0 <= event.y < SIZE):
            return
        red, green, blue = self.scaled.getpixel((event.x, event.y))
        self.color.set(f"#{red:02x}{green:02x}{blue:02x}")
        self.check()

    def use_frame(self, image):
        pick_region(self, image, "Drag tightly around the open wheel",
                    lambda region: self.use_crop(crop(image, region), region))

    def use_crop(self, image, region):
        self.image = image.convert("RGB")
        self.region = region
        self.reference = self.draft.add_visual(self.image)
        self.draw()
        self.status.set("Click the highlight to pick a color. Assign at least one slot before saving.")

    def configuration(self, *, preview=False):
        if self.image is None:
            raise ValueError("Open a screenshot and select the wheel first.")
        try:
            angle, tolerance = float(self.angle.get()), int(self.tolerance.get())
        except ValueError as exc:
            raise ValueError("Enter a numeric angle and an integer color tolerance.") from exc
        # The detector needs the geometry for a preview even before the first assignment.
        slots = self.slots if any(self.slots) or not preview else ["off"] * len(self.slots)
        return RadialMenu().override({**self.config.as_dict(), "enabled": True, "reference": self.reference,
                                      "region": self.region, "highlight": self.color.get(), "slots": slots,
                                      "first_angle": angle, "tolerance": tolerance,
                                      "require_match": self.require_match.get()})

    def test_frame(self, image):
        if not self.region:
            raise ValueError("Select the open wheel first.")
        self.check(crop(image, self.region))

    def check(self, image=None):
        """Inspect one frame and select its highlighted row without changing its preset."""
        try:
            detector = RadialDetector(self.configuration(preview=True), self.image)
            reading = detector.inspect(self.image if image is None else image)
            if reading.hover is not None:
                key = str(reading.hover)
                self.rows.selection_set(key)
                self.rows.see(key)
                self.select()
                message = f"Slot {reading.hover + 1} → {self.preset.get()}"
            else:
                message = "No clear highlight" if reading.visible else "Wheel closed"
            self.status.set(f"{message} · Wheel similarity {reading.similarity:.0%}")
        except ValueError as exc:
            self.status.set(str(exc))

    def save(self):
        try:
            config = self.configuration()
            RadialDetector(config, self.image)
            self.commit(replace(self.draft.feedback, radial=config))
        except ValueError as exc:
            self.status.set(str(exc))
