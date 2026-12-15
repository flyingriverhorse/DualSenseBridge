"""Teach the visible first-person part of a game without an item icon."""

from dataclasses import asdict, replace
import tkinter as tk
from tkinter import ttk

from PIL import ImageTk

from src.detection.equipment import EquipmentDetector, features
from src.games.vision import Equipment, Example, label
from src.ui.calibration import VisualDialog, crop, pick_region


class EquipmentDialog(VisualDialog):
    """Collect multiple views of a visible item, all from one game-relative rectangle."""

    def __init__(self, tab):
        super().__init__(tab, "First-person view", "Open a full screenshot and drag around a detailed, visible item. "
                         "Leave out the background. Later images reuse that area. Add examples from different scenes.")
        self.config = self.draft.feedback.equipment
        self.region = self.config.region
        self.samples = list(self.config.samples)
        self.image = None
        self.name = tk.StringVar(self)
        self.preset = tk.StringVar(self, "light_all" if "light_all" in self.presets else self.presets[0])
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        self.preview = tk.Canvas(row, width=190, height=126, bg="#202833", highlightthickness=0)
        self.preview.pack(side="left", padx=(0, 10))
        fields = ttk.Frame(row)
        fields.pack(side="left", fill="x", expand=True)
        for i, (text, var) in enumerate((("Item name", self.name), ("Preset", self.preset))):
            ttk.Label(fields, text=text).grid(row=i, column=0, sticky="w", padx=(0, 8))
            if i == 0:
                widget = ttk.Entry(fields, textvariable=var)
            else:
                widget = ttk.Combobox(fields, textvariable=var, values=self.presets, state="readonly")
            widget.grid(row=i, column=1, sticky="ew", pady=(0, 6))
        fields.columnconfigure(1, weight=1)
        self.add_button = ttk.Button(fields, text="Add example", command=self.add)
        self.add_button.grid(row=2, column=1, sticky="ew")
        row = ttk.Frame(self.body)
        row.pack(fill="x", pady=(10, 4))
        self.info = ttk.Label(row)
        self.info.pack(side="left")
        ttk.Button(row, text="Remove selected", command=self.remove).pack(side="right")
        group = ttk.Frame(self.body)
        group.pack(fill="x")
        self.rows = ttk.Treeview(group, columns=("name", "preset"), show="headings", selectmode="browse", height=5)
        for key in ("name", "preset"):
            self.rows.heading(key, text=key.title())
            self.rows.column(key, width=242)
        scroll = ttk.Scrollbar(group, command=self.rows.yview)
        scroll.pack(side="right", fill="y")
        self.rows.configure(yscrollcommand=scroll.set)
        self.rows.pack(fill="x", expand=True)
        self.rows.bind("<<TreeviewSelect>>", self.show_example)
        self.refresh()
        self.finish()
        if self.samples:
            self.rows.selection_set("0")

    def refresh(self):
        self.rows.delete(*self.rows.get_children())
        for i, sample in enumerate(self.samples):
            self.rows.insert("", "end", iid=str(i), values=(sample.name, sample.preset))
        self.info.configure(text=f"{len(self.samples)} of 32 examples" +
                            (f" · {self.config.model}" if self.config.model else ""))
        self.image = None
        self.show(None)
        self.add_button.state(["disabled"])
        self.status.set("Open another full screenshot to reuse this area." if self.region else
                        "Pick an area in a screenshot to start. Only added crops will be saved.")

    def show(self, image):
        self.preview.delete("all")
        if image is None:
            self.preview.create_text(95, 63, text="No view selected", fill="white")
            return
        thumb = image.copy()
        thumb.thumbnail((190, 126))
        self.photo = ImageTk.PhotoImage(thumb, master=self)
        self.preview.create_image(95, 63, image=self.photo)

    def show_example(self, event):
        if self.rows.selection():
            sample = self.samples[int(self.rows.selection()[0])]
            self.image = None
            self.add_button.state(["disabled"])
            self.name.set(sample.name)
            self.preset.set(sample.preset)
            try:
                self.show(self.draft.visual(sample.image))
            except (OSError, ValueError):
                self.show(None)
                self.status.set("Example missing. Remove the row or restore its PNG before saving.")

    def use_frame(self, image):
        if self.region:
            self.use_crop(crop(image, self.region), self.region)
        else:
            pick_region(self, image, "Drag around the visible item",
                        lambda region: self.use_crop(crop(image, region), region))

    def use_crop(self, image, region):
        """Preview an example before adding its pixels to the draft."""
        self.rows.selection_remove(*self.rows.selection())
        self.image = image
        self.new_region = region
        self.show(image)
        self.add_button.state(["!disabled"])
        self.status.set("Enter an item name and preset, then choose Add example.")

    def add(self):
        try:
            name = label(self.name.get(), "name for this item")
            if self.image is None or features(self.image) is None:
                raise ValueError("Choose a more detailed area at least 40 pixels across with clear edges.")
            if len(self.samples) >= 32:
                raise ValueError("Remove a sample first or use a game-specific model.")
            if self.region and tuple(self.region) != tuple(self.new_region):
                raise ValueError("Use the existing area or remove all examples to select a new one.")
            self.region = self.new_region
            self.samples.append(Example(name, self.preset.get(), self.draft.add_visual(self.image)))
            self.refresh()
            self.rows.selection_set(str(len(self.samples) - 1))
            self.rows.see(str(len(self.samples) - 1))
        except ValueError as exc:
            self.status.set(str(exc))

    def remove(self):
        if self.rows.selection():
            self.samples.pop(int(self.rows.selection()[0]))
            if not self.samples and not self.config.model:
                self.region = ()
            self.refresh()

    def settings(self):
        """Retain the model's original input shape and class order while editing examples."""
        equipment = self.config.override({"enabled": True, "region": self.region,
                                          "samples": [asdict(s) for s in self.samples]})
        return replace(self.draft.feedback, equipment=equipment)

    def test_frame(self, image):
        trial = self.settings()
        self.draft.feedback = trial
        detector = EquipmentDetector(self.draft)
        match, score = detector.match(crop(image, self.region))
        name = f"{match['name']} → {match['preset']}" if match else "No clear match"
        self.status.set(f"{name} ({score:.0%})" + (f" · {detector.warning}" if detector.warning else ""))

    def save(self):
        try:
            if self.image is not None:
                raise ValueError("Choose Add example to include this image before saving.")
            if not self.samples and not self.config.model and self.config.configured:
                # A packaged profile may also supply examples. Revert to it if all personal views are removed.
                fallback = self.draft.defaults.equipment
                self.commit(replace(self.draft.feedback, equipment=replace(fallback, enabled=False)
                                    if fallback.configured else Equipment()))
            else:
                self.commit(self.settings())
        except ValueError as exc:
            self.status.set(str(exc))
