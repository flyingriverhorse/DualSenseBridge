"""Shared screenshot selection and per-game HUD calibration in the Windows UI."""

from copy import copy
from dataclasses import replace
import tkinter as tk
from tkinter import filedialog, ttk

from PIL import Image, ImageTk

from src.detection.dynamic import Detector, bounds
from src.detection.hud_capture import capture_once
from src.games.vision import read_areas


def crop(image, region):
    """Use the exact same normalized coordinates as live client-area capture."""
    x, y, w, h = bounds((0, 0, *image.size), region)
    return image.crop((x, y, x + w, y + h))


def pick_region(owner, image, prompt, accept):
    """Select an area on a scaled copy. Always crop the original screenshot."""
    previous = owner.grab_current()
    dialog = tk.Toplevel(owner)
    dialog.title(prompt + " · Esc to cancel")
    dialog.transient(owner.winfo_toplevel())
    scaled = image.copy()
    scaled.thumbnail((int(owner.winfo_screenwidth() * .85), int(owner.winfo_screenheight() * .8)))
    w, h = scaled.size
    canvas = tk.Canvas(dialog, width=w, height=h, highlightthickness=0, cursor="crosshair")
    canvas.pack()
    canvas.photo = ImageTk.PhotoImage(scaled, master=canvas)
    canvas.create_image(0, 0, image=canvas.photo, anchor="nw")
    outline = canvas.create_rectangle(0, 0, 0, 0, outline="#1cfaac", width=2)
    start = [0, 0]

    def close():
        dialog.destroy()
        if previous is not None and previous.winfo_exists():
            previous.grab_set()

    def finish(event):
        x, right = sorted((start[0], min(w, max(0, event.x))))
        y, bottom = sorted((start[1], min(h, max(0, event.y))))
        region = (x / w, y / h, (right - x) / w, (bottom - y) / h)
        try:
            bounds((0, 0, *image.size), region)
            accept(region)
        except (ValueError, OSError) as exc:
            dialog.title(str(exc))
            return
        close()

    def begin(event):
        start[:] = event.x, event.y

    canvas.bind("<Button-1>", begin)
    canvas.bind("<B1-Motion>", lambda e: canvas.coords(outline, *start, e.x, e.y))
    canvas.bind("<ButtonRelease-1>", finish)
    dialog.protocol("WM_DELETE_WINDOW", close)
    dialog.bind("<Escape>", lambda _: close())
    dialog.grab_set()
    dialog.focus_force()
    return dialog


class VisualDialog(tk.Toplevel):
    """Stage visual settings in memory until the player chooses Save."""

    def __init__(self, tab, title, instructions):
        super().__init__(tab)
        self.title(f"{title} · {tab.pack_data.exe}")
        self.tab = tab
        self.draft = copy(tab.pack_data)
        self.draft.pending_visuals = {}
        self.presets = sorted(tab.presets)
        self.status = tk.StringVar(self)
        self.pending = None
        self.transient(tab.winfo_toplevel())
        self.resizable(False, False)
        self.bind("<Escape>", lambda _: self.destroy())
        self.body = ttk.Frame(self, padding=14)
        self.body.pack(fill="both", expand=True)
        ttk.Label(self.body, text=instructions, wraplength=530, justify="left").pack(anchor="w")
        row = ttk.Frame(self.body)
        row.pack(fill="x", pady=10)
        ttk.Button(row, text="Open screenshot…", command=self.open_image).pack(side="left")
        self.timer = ttk.Button(row, text="Capture in 5 s", command=self.countdown)
        self.timer.pack(side="left", padx=6)
        ttk.Button(row, text="Test screenshot…", command=lambda: self.open_image(test=True)).pack(side="right")
        self.grab_set()

    def finish(self):
        """Add the same explicit save and cancel controls to each calibration window."""
        ttk.Label(self.body, textvariable=self.status, foreground="#245995", wraplength=530,
                  justify="left").pack(anchor="w", pady=8)
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        ttk.Button(row, text="Cancel", command=self.destroy).pack(side="left")
        self.save_button = ttk.Button(row, text="Save", command=self.save)
        self.save_button.pack(side="right")

    def commit(self, settings):
        """Keep failed validation and cancelled changes out of the active game pack."""
        pack = self.tab.pack_data
        if not pack or pack.exe != self.draft.exe:
            raise ValueError("The selected game changed. Close this window and select the game again.")
        previous = pack.pending_visuals
        pack.pending_visuals = dict(self.draft.pending_visuals)
        if self.tab.change_feedback(settings):
            self.destroy()
        else:
            pack.pending_visuals = previous
            self.status.set(self.tab.note.get())

    def open_image(self, test=False):
        self.cancel()
        path = filedialog.askopenfilename(parent=self, filetypes=[("Game screenshot", "*.png *.jpg *.jpeg *.bmp")])
        if path:
            try:
                with Image.open(path) as source:
                    image = source.convert("RGB")
                if test:
                    self.test_frame(image)
                else:
                    self.use_frame(image)
            except (OSError, ValueError, TypeError) as exc:
                self.status.set(str(exc))

    def countdown(self, seconds=5):
        """Capture a single foreground game frame after an explicit countdown."""
        if seconds:
            self.timer.configure(text=f"Cancel ({seconds})", command=self.cancel)
            self.status.set(f"Switch to {self.draft.exe} and show the area to learn.")
            self.pending = self.after(1000, self.countdown, seconds - 1)
            return
        self.pending = None
        self.cancel()
        try:
            image = capture_once(self.draft.exe, None)
            self.lift()
            self.use_frame(image)
        except Exception as exc:
            self.status.set(f"Capture failed · {exc}")

    def cancel(self):
        if self.pending is not None:
            self.after_cancel(self.pending)
            self.pending = None
        self.timer.configure(text="Capture in 5 s", command=self.countdown)

    def destroy(self):
        """Closing the dialog also cancels a pending screenshot."""
        self.cancel()
        super().destroy()

    def use_frame(self, image):
        raise NotImplementedError

    def test_frame(self, image):
        raise NotImplementedError

    def save(self):
        raise NotImplementedError


class RegionsDialog(VisualDialog):
    """Edit the named locations searched for one game's active icon."""

    def __init__(self, tab):
        super().__init__(tab, "HUD areas", "Give each location a name, then open a game screenshot and drag "
                         "around the active icon. The first area is used for teaching. All areas are checked in play.")
        self.areas = list(self.draft.hud_areas)
        self.name = tk.StringVar(self)
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        ttk.Label(row, text="New area").pack(side="left")
        ttk.Entry(row, textvariable=self.name, width=17).pack(side="left", padx=6)
        ttk.Button(row, text="Remove", command=self.remove).pack(side="right")
        ttk.Button(row, text="Make first", command=self.make_first).pack(side="right", padx=6)
        self.rows = ttk.Treeview(self.body, columns=("name", "position", "size"), show="headings",
                                 selectmode="browse", height=8)
        for key, text in (("name", "Area"), ("position", "Left · Top"), ("size", "Width · Height")):
            self.rows.heading(key, text=text)
            self.rows.column(key, width=164)
        self.rows.pack(fill="x", pady=(8, 0))
        self.refresh()
        self.finish()

    def refresh(self):
        self.rows.delete(*self.rows.get_children())
        for i, area in enumerate(self.areas):
            x, y, w, h = area.region
            self.rows.insert("", "end", iid=str(i), values=(area.name, f"{x:.1%} · {y:.1%}", f"{w:.1%} · {h:.1%}"))
        self.rows.selection_set("0")
        self.name.set(f"Area {len(self.areas) + 1}")
        self.status.set(f"{len(self.areas)} of 8 areas · Test with a full game screenshot before saving.")

    def use_frame(self, image):
        pick_region(self, image, "Drag around the active icon", self.add_area)

    def add_area(self, region):
        entries = [area.as_dict() for area in self.areas]
        self.areas = list(read_areas([*entries, {"name": self.name.get(), "region": region}]))
        self.refresh()
        self.rows.selection_set(str(len(self.areas) - 1))

    def remove(self):
        if len(self.areas) == 1:
            self.status.set("Keep at least one area. Add a new location before removing the last one.")
        elif self.rows.selection():
            self.areas.pop(int(self.rows.selection()[0]))
            self.refresh()

    def make_first(self):
        if self.rows.selection():
            self.areas.insert(0, self.areas.pop(int(self.rows.selection()[0])))
            self.refresh()

    def test_frame(self, image):
        detector = Detector(self.draft)
        _, score = detector.update_regions([(a.name, crop(image, a.region)) for a in self.areas], 0.)
        item = detector.previous
        match = f"{item['name']} → {item['preset']}" if item else "No clear match"
        self.status.set(f"{detector.location or 'HUD'} · {match} ({score:.0%})")

    def save(self):
        self.commit(replace(self.draft.feedback, hud=True, hud_regions=tuple(self.areas)))
