"""Render the automatic detection screen from a temporary, self-contained game profile."""

import json
from pathlib import Path
import tempfile

from PIL import Image, ImageDraw


def open_wheel():
    """Draw a demonstration menu with a highlighted section."""
    image = Image.new("RGB", (240, 240), "#273c4d")
    draw = ImageDraw.Draw(image)
    for i in range(8):
        angle = -90 + 45 * i
        draw.pieslice((4, 4, 236, 236), angle - 21.5, angle + 21.5,
                      fill="#ffb532" if i == 5 else "#172431", outline="#c1d9e7", width=2)
    draw.ellipse((64, 64, 176, 176), fill="#10212e", outline="#a4bdcc", width=2)
    draw.ellipse((97, 97, 143, 143), outline="#ffb532", width=2)
    draw.polygon([(120, 84), (128, 120), (120, 115), (112, 120)], fill="#98ead8")
    draw.polygon([(120, 156), (128, 120), (120, 125), (112, 120)], fill="#d2e0e5")
    return image


def scanner():
    """Draw a small screen with a detailed instrument panel for first-person matching."""
    image = Image.new("RGB", (380, 250), "#24333a")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((24, 21, 358, 229), radius=25, fill="#192530", outline="#90abba", width=6)
    draw.rounded_rectangle((46, 44, 248, 204), radius=12, fill="#0b262c", outline="#69a699", width=2)
    for radius in (22, 43, 65):
        draw.ellipse((147 - radius, 124 - radius, 147 + radius, 124 + radius), outline="#4b9e8d", width=2)
    draw.line((147, 54, 147, 195), fill="#5bb29f", width=2)
    draw.line((58, 124, 234, 124), fill="#5bb29f", width=2)
    draw.line((147, 124, 189, 76), fill="#90ffe5", width=4)
    for x, y in ((110, 110), (169, 105), (164, 149), (117, 168)):
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill="#e1fff7")
    for x in (267, 303):
        for i in range(4):
            y = 55 + i * 36
            draw.rounded_rectangle((x, y, x + 24, y + 22), radius=4, outline="#a9c2ce", width=2,
                                   fill="#ffb532" if i == 1 and x == 267 else "#425766")
    return image


def visual_examples(tab, capture):
    """Show only sources supplied by each game, without opening personal calibration tools."""
    tab.open_game("007firstlight.exe")
    capture(tab.winfo_toplevel(), "feedback")
    areas = tab.configure_hud()
    areas.name.set("Left")
    areas.add_area((.02, .76, .28, .23))
    capture(areas, "feedback-areas")
    areas.destroy()
    with tempfile.TemporaryDirectory(prefix="dsb-demo-game-") as folder:
        game = Path(folder)
        (game / "visuals").mkdir()
        scanner().save(game / "visuals/scanner.png")
        profile = {"_exe": ["adventure.exe"], "detection": {
            "radial": {"enabled": True},
            "equipment": {"region": [.55, .6, .4, .3], "samples": [
                {"name": "Scanner", "preset": "investigate", "image": "visuals/scanner.png"}
            ]},
        }}
        source = game / "profile.json"
        source.write_text(json.dumps(profile), encoding="utf-8")
        tab.sources["adventure.exe"] = source
        try:
            tab.open_game("adventure.exe")
            capture(tab.winfo_toplevel(), "feedback-auto")
        finally:
            del tab.sources["adventure.exe"]
            tab.open_game("007firstlight.exe")
